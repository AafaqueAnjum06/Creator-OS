import time
import threading
import uuid

from fastapi import FastAPI, Request, status, Depends
from fastapi.exceptions import RequestValidationError, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.config import settings
from app.core.logger import logger
from app.api.dependencies import get_db

from app.api.v1.auth import router as auth_router
from app.api.v1.youtube import router as youtube_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.creator_brain import router as creator_brain_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.audit_logs import router as audit_logs_router
from app.api.v1.feature_flags import router as feature_flags_router
from app.api.v1.creator_scores import router as creator_scores_router
from app.api.v1.admin import router as admin_router
from app.api.v1.metrics import router as metrics_router

from app.services.environment_validation_service import EnvironmentValidationService
from app.services.metrics_service import track_api_time, track_api_error
from app.services.feature_flag_service import FeatureFlagService

if settings.SENTRY_DSN:
    try:
        import sentry_sdk
        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            traces_sample_rate=0.1,
            profiles_sample_rate=0.1,
            enable_tracing=True,
        )
    except ImportError:
        pass

RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_WINDOW = 120


class InMemoryRateLimiter:
    def __init__(self):
        self._requests: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        cutoff = now - RATE_LIMIT_WINDOW
        with self._lock:
            timestamps = self._requests.get(key, [])
            timestamps = [t for t in timestamps if t > cutoff]
            if len(timestamps) >= RATE_LIMIT_REQUESTS:
                return False
            timestamps.append(now)
            self._requests[key] = timestamps
        return True


rate_limiter = InMemoryRateLimiter()


class RateLimitMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        if path.startswith("/api/v1"):
            client = scope.get("client")
            client_ip = client[0] if client else "unknown"
            if not rate_limiter.is_allowed(client_ip):
                response = JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "success": False,
                        "error": {
                            "message": "Rate limit exceeded. Try again later."
                        }
                    }
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        request.state.request_id = request_id

        start_time = time.time()

        logger.info(
            "request_id=%s method=%s path=%s",
            request_id, request.method, request.url.path,
        )

        response = await call_next(request)

        elapsed_ms = (time.time() - start_time) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = str(round(elapsed_ms, 1))

        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "font-src 'self' data:; "
            "connect-src 'self' https:; "
            "frame-ancestors 'none';"
        )
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), interest-cohort=()"
        )
        response.headers["X-XSS-Protection"] = "0"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        return response


class MetricsTrackingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        elapsed_ms = (time.time() - start_time) * 1000

        if request.url.path.startswith("/api/v1"):
            try:
                from app.core.database import SessionLocal as MetricsSession
                ms = MetricsSession()
                try:
                    endpoint = request.url.path.replace("/api/v1/", "").replace("/", ".")
                    track_api_time(ms, endpoint, elapsed_ms)
                    if response.status_code >= 500:
                        track_api_error(ms, endpoint)
                    ms.commit()
                finally:
                    ms.close()
            except Exception:
                pass

        return response


API_VERSION = "2.1.0"


class APIVersionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-API-Version"] = API_VERSION
        return response


# Run startup validation
try:
    EnvironmentValidationService.validate_all()
except SystemExit:
    raise

app = FastAPI(
    title="Creator Analytics Assistant",
    version=API_VERSION
)

# Middleware order (outermost first = last added)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(MetricsTrackingMiddleware)

session_secret = settings.SESSION_SECRET_KEY or settings.JWT_SECRET_KEY
app.add_middleware(
    SessionMiddleware,
    secret_key=session_secret,
    max_age=None,
    session_cookie="session",
    same_site="lax",
    https_only=settings.SECURE_COOKIES
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(APIVersionMiddleware)

# Exception Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.warning(
        "request_id=%s status=%d detail=%s",
        request_id, exc.status_code, exc.detail,
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "message": exc.detail,
                "request_id": request_id,
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", "unknown")
    errors = exc.errors()
    error_messages = []
    for err in errors:
        loc = " -> ".join(str(p) for p in err.get("loc", []))
        msg = err.get("msg", "invalid value")
        error_messages.append(f"{loc}: {msg}")

    message = "Validation failed: " + ", ".join(error_messages)
    logger.warning(
        "request_id=%s validation error on %s: %s",
        request_id, request.url.path, message,
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": {
                "message": message,
                "request_id": request_id,
            }
        }
    )

@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception(
        "request_id=%s unexpected error on %s: %s",
        request_id, request.url.path, str(exc),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": {
                "message": "An unexpected error occurred. Please try again later.",
                "request_id": request_id,
            }
        }
    )

# Startup event
@app.on_event("startup")
def on_startup():
    logger.info("Starting Creator Analytics Assistant v%s", API_VERSION)
    try:
        from app.core.database import SessionLocal
        from app.services.feature_flag_service import FeatureFlagService
        db = SessionLocal()
        try:
            FeatureFlagService.ensure_default_flags(db)
            db.commit()
            logger.info("Feature flags initialized")
        except Exception as e:
            db.rollback()
            logger.warning("Could not initialize feature flags: %s", e)
        finally:
            db.close()
    except Exception as e:
        logger.warning("Feature flag initialization skipped: %s", e)

# Shutdown event
@app.on_event("shutdown")
def on_shutdown():
    logger.info("Shutting down Creator Analytics Assistant v%s", API_VERSION)

# Routers
app.include_router(
    auth_router,
    prefix="/api/v1"
)

app.include_router(
    youtube_router,
    prefix="/api/v1"
)

app.include_router(
    dashboard_router,
    prefix="/api/v1"
)

app.include_router(
    creator_brain_router,
    prefix="/api/v1"
)

app.include_router(
    jobs_router,
    prefix="/api/v1"
)

app.include_router(
    audit_logs_router,
    prefix="/api/v1"
)

app.include_router(
    feature_flags_router,
    prefix="/api/v1"
)

app.include_router(
    creator_scores_router,
    prefix="/api/v1"
)

app.include_router(
    admin_router,
    prefix="/api/v1"
)

app.include_router(
    metrics_router,
    prefix="/api/v1"
)


@app.get("/")
def root():
    return {
        "success": True,
        "data": {
            "message": "Creator Analytics Assistant API",
            "version": API_VERSION,
        }
    }


@app.get("/api/v1/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        logger.info("Health check: healthy")
        return {
            "success": True,
            "data": {
                "status": "healthy",
                "database": "connected",
                "version": API_VERSION,
            }
        }
    except Exception as e:
        logger.error("Health check: database unavailable - %s", str(e))
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "success": False,
                "error": {
                    "message": "Service unavailable",
                    "details": {
                        "database": "disconnected"
                    }
                }
            }
        )
