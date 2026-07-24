from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import status

from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.api.dependencies import get_current_user

from app.schemas.user import CurrentUser

from app.models.channel import Channel
from app.repositories.channel_repository import ChannelRepository

from app.core.logger import logger
from app.services.full_sync_service import FullSyncService

router = APIRouter(
    prefix="/channels",
    tags=["Channels"],
)


@router.get("/me")
def list_my_channels(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    channels = ChannelRepository.get_all_by_user_id(db, current_user.id)
    return {
        "success": True,
        "data": [
            {
                "id": ch.id,
                "title": ch.title,
                "youtube_channel_id": ch.youtube_channel_id,
                "thumbnail_url": ch.thumbnail_url,
                "subscribers": ch.subscriber_count,
                "videos": ch.video_count,
                "views": ch.view_count,
                "last_intelligence_updated_at": ch.last_intelligence_updated_at,
            }
            for ch in channels
        ],
    }


@router.get("/{channel_id}/sync-history")
def get_sync_history(
    channel_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 10,
):
    channel = db.query(Channel).filter(
        Channel.id == channel_id,
        Channel.user_id == current_user.id,
    ).first()
    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found",
        )

    return {
        "success": True,
        "data": [],
    }


@router.post("/{channel_id}/full-sync")
def trigger_full_sync(
    channel_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    channel = db.query(Channel).filter(
        Channel.id == channel_id,
        Channel.user_id == current_user.id,
    ).first()
    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found",
        )

    logger.info(
        "Starting full sync for user_id=%d, channel_id=%d",
        current_user.id, channel_id,
    )
    result = FullSyncService.sync_user(
        db=db,
        user_id=current_user.id,
    )
    db.commit()

    return {
        "success": True,
        "data": {
            **result,
            "job_id": 0,
        },
    }
