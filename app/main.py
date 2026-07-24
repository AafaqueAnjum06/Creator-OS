import time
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
from app.api.dependencies import get_db, require_admin
from app.schemas.user import CurrentUser

from app.api.v1.auth import router as auth_router
from app.api.v1.youtube import router as youtube_router
from app.api.v1.channels import router as channels_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.creator_brain import router as creator_brain_router

from app.api.v1.creator_scores import router as creator_scores_router
from app.api.v1.recommendation_feedback import router as recommendation_feedback_router
from app.api.v1.admin import router as admin_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.intelligence_v2.router import router as intelligence_v2_router

from app.services.environment_validation_service import EnvironmentValidationService
from app.utils.rate_limiter import RateLimiter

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

rate_limiter = RateLimiter()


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
            "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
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
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-Request-ID"],
)

app.add_middleware(RequestIDMiddleware)
app.add_middleware(SecurityHeadersMiddleware)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SESSION_SECRET_KEY,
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
        db = SessionLocal()
        try:
            db.commit()
        except Exception:
            db.rollback()
        finally:
            db.close()
    except Exception:
        pass

# Shutdown event
@app.on_event("shutdown")
def on_shutdown():
    logger.info("Shutting down Creator Analytics Assistant v%s", API_VERSION)
    try:
        from app.core.database import engine
        engine.dispose()
    except Exception:
        pass
    try:
        rate_limiter.close()
    except Exception:
        pass
    try:
        import sentry_sdk
        sentry_sdk.flush(timeout=2)
    except Exception:
        pass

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
    channels_router,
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
    creator_scores_router,
    prefix="/api/v1"
)

app.include_router(
    admin_router,
    prefix="/api/v1"
)

app.include_router(
    recommendation_feedback_router,
    prefix="/api/v1"
)

app.include_router(
    jobs_router,
    prefix="/api/v1"
)

app.include_router(
    feedback_router,
    prefix="/api/v1"
)

app.include_router(
    intelligence_v2_router,
    prefix=""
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
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    if db_ok:
        return {
            "success": True,
            "data": {
                "status": "healthy",
                "version": API_VERSION,
            }
        }

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "success": False,
            "data": {
                "status": "unavailable",
                "version": API_VERSION,
            }
        }
    )



