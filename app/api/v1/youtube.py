from urllib import response

from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.api.dependencies import get_current_user

from app.models.user import User

from app.repositories.user_repository import UserRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService

from app.services.channel_service import ChannelService

from app.repositories.channel_repository import (
    ChannelRepository
)

from app.services.video_sync_service import (
    VideoSyncService
)

from app.services.sync_service import (
    SyncService
)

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

    response = (
    YouTubeService.get_my_channel(
        access_token
    )
)

    channel_data = response["items"][0]

    channel = (
        ChannelService.get_or_create_channel(
            db=db,
            user_id=current_user.id,
            channel_data=channel_data
        )
    )

    return {
        "id": channel.id,
        "title": channel.title,
        "youtube_channel_id":
            channel.youtube_channel_id
    }

@router.get("/sync-videos")
def sync_videos(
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

    channel = (
        ChannelRepository.get_by_user_id(
            db,
            current_user.id
        )
    )

    if channel is None:

        return {
            "error": "Connect channel first"
        }

    playlist_id = (
        YouTubeService.get_uploads_playlist_id(
            access_token
        )
    )

    videos_response = (
        YouTubeService.get_videos_from_playlist(
            access_token,
            playlist_id
        )
    )

    created_count = (
        VideoSyncService.sync_videos(
            db,
            channel,
            videos_response
        )
    )

    return {
        "videos_created": created_count
    }

@router.get("/sync-analytics")
def sync_analytics(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    synced_count = (
        SyncService.sync_analytics(
            db,
            current_user.id
        )
    )

    return {
        "message":
            "Analytics synced successfully",
        "videos_synced":
            synced_count
    }