import time
import threading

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


app = FastAPI(
    title="Creator Analytics Assistant",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

API_VERSION = "2.0.0"


class APIVersionMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-API-Version"] = API_VERSION
        return response


app.add_middleware(APIVersionMiddleware)

# Exception Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "message": exc.detail
            }
        }
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    error_messages = []
    for err in errors:
        loc = " -> ".join(str(p) for p in err.get("loc", []))
        msg = err.get("msg", "invalid value")
        error_messages.append(f"{loc}: {msg}")
    
    message = "Validation failed: " + ", ".join(error_messages)
    logger.warning("Validation error on %s: %s", request.url.path, message)
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": {
                "message": message
            }
        }
    )

@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.exception("Unexpected error on %s: %s", request.url.path, str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": {
                "message": "An unexpected error occurred. Please try again later."
            }
        }
    )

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


@app.get("/")
def root():
    return {
        "success": True,
        "data": {
            "message": "Creator Analytics Assistant API"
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
                "database": "connected"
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
