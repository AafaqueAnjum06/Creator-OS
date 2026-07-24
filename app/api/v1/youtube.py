from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.api.dependencies import get_current_user
from app.schemas.user import CurrentUser

from app.repositories.user_repository import UserRepository
from app.repositories.channel_repository import ChannelRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService

from app.services.channel_service import ChannelService

from app.services.video_sync_service import (
    VideoSyncService
)

from app.services.sync_service import (
    SyncService
)

from app.services.consistency_service import (
    ConsistencyService
)

from app.services.historical_snapshot_service import (
    HistoricalSnapshotService,
)

from app.schemas.common import SuccessResponse
from app.schemas.youtube import ConnectChannelData, SyncVideosData, SyncAnalyticsData

from app.core.logger import logger
from app.services.full_sync_service import FullSyncService
router = APIRouter(
    prefix="/youtube",
    tags=["YouTube"]
)


@router.get("/connect", response_model=SuccessResponse[ConnectChannelData])
def connect_youtube(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    refresh_token = UserRepository.get_refresh_token(
        db,
        current_user.id
    )

    if not refresh_token:
        logger.warning(
            "No refresh token for user_id=%s on YouTube connect",
            current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: refresh token unavailable",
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

    db.commit()

    db.flush()

    HistoricalSnapshotService.initialize_for_user(
        db, current_user.id,
    )
    db.commit()

    return {
        "success": True,
        "data": {
            "id": channel.id,
            "title": channel.title,
            "youtube_channel_id":
                channel.youtube_channel_id
        }
    }


@router.post("/disconnect")
def disconnect_youtube(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    channels = ChannelRepository.get_all_by_user_id(db, current_user.id)

    for ch in channels:
        ChannelRepository.delete(db, ch)

    UserRepository.clear_refresh_token(db, current_user.id)

    db.commit()

    db.flush()
    db.commit()

    logger.info(
        "YouTube disconnect: user_id=%d, channels_disconnected=%d",
        current_user.id, len(channels),
    )

    return {
        "success": True,
        "data": {
            "disconnected": True,
            "channels_disconnected": len(channels),
        },
    }


@router.get("/sync-videos", response_model=SuccessResponse[SyncVideosData])
def sync_videos(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    refresh_token = UserRepository.get_refresh_token(
        db,
        current_user.id
    )

    if not refresh_token:
        logger.warning(
            "No refresh token for user_id=%s on video sync",
            current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: refresh token unavailable",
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
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Connect a channel first before syncing videos"
        )

    playlist_id = (
        YouTubeService.get_uploads_playlist_id(
            access_token
        )
    )

    all_videos = (
        YouTubeService.get_all_videos_from_playlist(
            access_token,
            playlist_id
        )
    )

    created_count = (
        VideoSyncService.sync_videos(
            db,
            channel,
            all_videos
        )
    )

    channel.last_synced_at = datetime.now(timezone.utc)

    ConsistencyService.reconcile_channel_video_count(db, channel)
    db.commit()

    db.flush()

    logger.info(
        "Video sync endpoint: user_id=%d, "
        "videos_created=%d",
        current_user.id, created_count
    )

    return {
        "success": True,
        "data": {
            "videos_created": created_count
        }
    }

@router.get("/sync-analytics", response_model=SuccessResponse[SyncAnalyticsData])
def sync_analytics(
    current_user: CurrentUser = Depends(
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

    channel = ChannelRepository.get_by_user_id(
        db,
        current_user.id
    )

    if channel:
        channel.last_synced_at = datetime.now(timezone.utc)
        db.commit()

    db.flush()

    logger.info(
        "Analytics sync endpoint: user_id=%d, "
        "videos_synced=%d",
        current_user.id, synced_count
    )

    return {
        "success": True,
        "data": {
            "videos_synced": synced_count
        }
    }

@router.post("/sync-full")
def sync_full(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Starting full sync for user_id=%d", current_user.id)
    result = FullSyncService.sync_user(
        db=db,
        user_id=current_user.id,
    )
    db.commit()

    return {
        "success": True,
        "data": result,
    }