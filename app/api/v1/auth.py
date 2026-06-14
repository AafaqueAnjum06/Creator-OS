from fastapi import APIRouter
from fastapi import Request

from app.core.oauth import oauth
from app.core.config import settings

from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.services.auth_service import AuthService
from app.core.security import create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/login")
async def login(request: Request):
    return await oauth.google.authorize_redirect(
        request,
        settings.GOOGLE_REDIRECT_URI
    )

@router.get("/callback")
async def callback(
    request: Request,
    db: Session = Depends(get_db)
):

    token = await oauth.google.authorize_access_token(
        request
    )

    user_info = token["userinfo"]

    user = AuthService.get_or_create_user(
        db=db,
        google_id=user_info["sub"],
        email=user_info["email"],
        name=user_info["name"],
        picture=user_info.get("picture"),
    )

    access_token = create_access_token(
        {
            "sub": str(user.id)
        }
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }