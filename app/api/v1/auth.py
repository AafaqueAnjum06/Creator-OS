from fastapi import APIRouter
from fastapi import Request

from app.core.oauth import oauth
from app.core.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/login")
async def login(request: Request):

    return await oauth.google.authorize_redirect(
        request,
        settings.GOOGLE_REDIRECT_URI
    )