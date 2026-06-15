from fastapi import FastAPI

from starlette.middleware.sessions import SessionMiddleware
from app.core.config import settings

from app.api.v1.auth import router as auth_router

from app.api.v1.youtube import router as youtube_router

from app.api.v1.dashboard import (
    router as dashboard_router
)

app = FastAPI(
    title="Creator Analytics Assistant",
    version="2.0.0"
)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.JWT_SECRET_KEY
)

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


@app.get("/")
def root():
    return {
        "message": "Creator Analytics Assistant API"
    }