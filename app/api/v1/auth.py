from fastapi import APIRouter
from fastapi import Request
from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.oauth import oauth
from app.core.config import settings
from app.api.dependencies import get_db
from app.api.dependencies import get_current_user

from app.services.auth_service import AuthService

from app.core.security import create_access_token

from app.models.user import User

from app.schemas.common import SuccessResponse
from app.schemas.auth import UserData

from fastapi.responses import RedirectResponse

from app.core.logger import logger

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.get("/login")
async def login(request: Request):

    return await oauth.google.authorize_redirect(
    request,
    settings.GOOGLE_REDIRECT_URI,
    access_type="offline",
    prompt="consent"
    )


@router.get("/callback")
async def callback(
    request: Request,
    db: Session = Depends(get_db)
):

    token = await oauth.google.authorize_access_token(
        request
    )

    logger.info("Google OAuth login successful")

    user_info = token["userinfo"]

    user = AuthService.get_or_create_user(
        db=db,
        google_id=user_info["sub"],
        email=user_info["email"],
        name=user_info["name"],
        picture=user_info.get("picture"),
    )

    logger.info("Login success: user_id=%d", user.id)

    refresh_token = token.get("refresh_token")

    if refresh_token:

        AuthService.save_refresh_token(
            db,
            user,
            refresh_token
        )

    access_token = create_access_token(
        {
            "sub": str(user.id)
        }
    )

    response = RedirectResponse(
        url=f"{settings.FRONTEND_URL}/auth/callback"
    )

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        secure=settings.SECURE_COOKIES,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    return response


@router.get("/me", response_model=SuccessResponse[UserData])
def get_me(
    current_user: User = Depends(get_current_user)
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
