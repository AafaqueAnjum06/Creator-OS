import asyncio
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.config import settings
from app.core.logger import logger
from app.core.oauth import oauth
from app.core.security import create_access_token, verify_token
from app.repositories.token_blacklist_repository import TokenBlacklistRepository
from app.schemas.auth import UserData
from app.schemas.common import SuccessResponse
from app.schemas.user import CurrentUser
from app.services.auth_service import AuthService
from app.services.data_initialization_service import (
    DataInitializationService,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


def get_client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    client = request.client
    return client[0] if client else None


@router.get("/login")
async def login(request: Request):

    nonce = secrets.token_urlsafe(32)
    request.session["nonce"] = nonce

    return await oauth.google.authorize_redirect(
        request,
        settings.GOOGLE_REDIRECT_URI,
        access_type="offline",
        prompt="consent",
        nonce=nonce,
    )


@router.get("/callback")
async def callback(
    request: Request,
    db: Session = Depends(get_db)
):

    stored_nonce = request.session.pop("nonce", None)

    if not stored_nonce:
        logger.warning("Missing nonce in session — possible CSRF")
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/?error=csrf_missing_nonce")

    try:
        token = await oauth.google.authorize_access_token(request, nonce=stored_nonce)
    except Exception as e:
        logger.exception("OAuth token exchange failed: %s", str(e))
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/?error=token_exchange_failed")

    try:
        user_info = token.get("userinfo")
        if not user_info:
            resp = await oauth.google.get(
                "https://www.googleapis.com/oauth2/v3/userinfo",
                token=token,
            )
            resp.raise_for_status()
            user_info = resp.json()
    except Exception as e:
        logger.exception("Failed to fetch user info from Google: %s", str(e))
        return RedirectResponse(url=f"{settings.FRONTEND_URL}/?error=userinfo_failed")

    user = await asyncio.to_thread(
        AuthService.get_or_create_user,
        db=db,
        google_id=user_info["sub"],
        email=user_info["email"],
        name=user_info["name"],
        picture=user_info.get("picture"),
    )

    db.flush()

    logger.info("Login success: user_id=%d", user.id)

    refresh_token = token.get("refresh_token")

    if refresh_token:
        await asyncio.to_thread(
            AuthService.save_refresh_token,
            db,
            user,
            refresh_token
        )

    init_result = await asyncio.to_thread(
        DataInitializationService.prepare_user_data,
        db, user.id,
    )
    logger.info(
        "Login data init complete: user_id=%d, status=%s, source=%s, "
        "channels=%d, videos=%d, analytics=%d, snapshots_created=%d",
        user.id,
        init_result.get("status"),
        init_result.get("source"),
        init_result.get("channels", 0),
        init_result.get("videos", 0),
        init_result.get("analytics", 0),
        init_result.get("snapshots_created", 0),
    )

    access_token = create_access_token(
        {
            "sub": str(user.id)
        }
    )

    response = RedirectResponse(
        url=f"{settings.FRONTEND_URL}/auth/callback?access_token={access_token}"
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="none" if settings.SECURE_COOKIES else "lax",
        secure=settings.SECURE_COOKIES,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return response


@router.get("/logout")
async def logout(
    request: Request,
    db: Session = Depends(get_db)
):
    access_token = request.cookies.get("access_token")

    if access_token:
        try:
            payload = await asyncio.to_thread(verify_token, access_token)
            jti = payload.get("jti")
            exp = payload.get("exp")
            payload.get("sub")
            if jti and exp:
                expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
                await asyncio.to_thread(
                    TokenBlacklistRepository.add,
                    db, jti, expires_at
                )
                db.commit()
        except Exception:
            pass

    db.flush()

    response = RedirectResponse(url=settings.FRONTEND_URL)
    response.delete_cookie(
        key="access_token", path="/",
        samesite="none" if settings.SECURE_COOKIES else "lax",
        secure=settings.SECURE_COOKIES,
    )
    request.session.pop("nonce", None)
    return response


@router.get("/me", response_model=SuccessResponse[UserData])
def get_me(
    current_user: CurrentUser = Depends(get_current_user)
):

    return {
        "success": True,
        "data": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "picture": current_user.picture,
        }
    }
