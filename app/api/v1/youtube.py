from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.api.dependencies import get_current_user

from app.models.user import User

from app.repositories.user_repository import UserRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService


router = APIRouter(
    prefix="/youtube",
    tags=["YouTube"]
)


@router.get("/connect")
def connect_youtube(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    refresh_token = UserRepository.get_refresh_token(
        db,
        current_user.id
    )

    access_token = (
        GoogleTokenService.refresh_access_token(
            refresh_token
        )
    )

    channel_data = (
        YouTubeService.get_my_channel(
            access_token
        )
    )

    return channel_data