from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.services.channel_service import ChannelService
from app.services.consistency_service import ConsistencyService
from app.services.historical_snapshot_service import HistoricalSnapshotService
from app.services.sync_service import SyncService
from app.services.video_sync_service import VideoSyncService
from app.services.youtube_service import YouTubeService


def execute_sync_pipeline(
    db: Session,
    user_id: int,
    access_token: str,
) -> dict:
    channel_response = YouTubeService.get_my_channel(access_token)
    if not channel_response.get("items"):
        raise ValueError("No YouTube channel found")

    channels = []
    channel_objects = []
    total_videos_created = 0

    for channel_data in channel_response["items"]:
        channel = ChannelService.get_or_create_channel(
            db=db,
            user_id=user_id,
            channel_data=channel_data,
        )

        playlist_id = YouTubeService.get_uploads_playlist_id(
            access_token,
            channel.youtube_channel_id,
        )

        all_videos = YouTubeService.get_all_videos_from_playlist(
            access_token,
            playlist_id,
        )

        if all_videos:
            videos_created = VideoSyncService.sync_videos(
                db=db,
                channel=channel,
                youtube_items=all_videos,
            )
            total_videos_created += videos_created["created"]

        channel.last_synced_at = datetime.now(timezone.utc)
        db.flush()

        channels.append(channel.title)
        channel_objects.append(channel)

    analytics_synced = SyncService.sync_analytics(db=db, user_id=user_id)

    return {
        "channels": channels,
        "channel_objects": channel_objects,
        "videos_created": total_videos_created,
        "analytics_synced": analytics_synced,
    }


def finalize_sync_pipeline(
    db: Session,
    channel_objects: list,
    user_id: int,
    *,
    run_snapshots: bool = True,
) -> None:
    for channel in channel_objects:
        ConsistencyService.reconcile_channel_video_count(db, channel)

    if run_snapshots:
        HistoricalSnapshotService.initialize_for_user(db, user_id)

    db.commit()
