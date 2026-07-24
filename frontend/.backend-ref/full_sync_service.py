from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.user_repository import (
    UserRepository
)
from app.repositories.channel_repository import (
    ChannelRepository
)

from app.services.google_token_service import (
    GoogleTokenService
)

from app.services.youtube_service import (
    YouTubeService
)

from app.services.channel_service import (
    ChannelService
)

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

from app.tasks.creator_analysis_task import (
    CreatorAnalysisTask
)


class FullSyncService:

    @staticmethod
    def sync_user(
        db: Session,
        user_id: int
    ):
        logger.info("Sync start for user_id=%d", user_id)

        try:
            refresh_token = (
                UserRepository.get_refresh_token(
                    db,
                    user_id
                )
            )

            if not refresh_token:
                raise Exception(
                    "No refresh token found"
                )

            access_token = (
                GoogleTokenService.refresh_access_token(
                    refresh_token
                )
            )

            channel_response = (
                YouTubeService.get_my_channel(
                    access_token
                )
            )

            if not channel_response["items"]:
                raise Exception(
                    "No YouTube channel found"
                )

            total_videos_created = 0
            synced_channels = []
            synced_channel_objects = []

            for channel_data in channel_response["items"]:

                channel = (
                    ChannelService.get_or_create_channel(
                        db=db,
                        user_id=user_id,
                        channel_data=channel_data
                    )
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

                videos_created = (
                    VideoSyncService.sync_videos(
                        db=db,
                        channel=channel,
                        youtube_items=all_videos
                    )
                )

                channel.last_synced_at = datetime.now(timezone.utc)
                db.flush()

                total_videos_created += videos_created
                synced_channels.append(channel.title)
                synced_channel_objects.append(channel)

            analytics_synced = (
                SyncService.sync_analytics(
                    db=db,
                    user_id=user_id
                )
            )

            for channel in synced_channel_objects:
                ConsistencyService.reconcile_channel_video_count(
                    db, channel
                )

            HistoricalSnapshotService.initialize_for_user(
                db, user_id,
            )

            db.commit()

            try:
                CreatorAnalysisTask.run_for_user(
                    db, user_id
                )
            except Exception as analysis_error:
                logger.warning(
                    "Creator analysis failed after sync for user_id=%d: %s",
                    user_id, str(analysis_error)
                )

            logger.info(
                "Sync success for user_id=%d, channels=%s, "
                "videos_created=%d, analytics_synced=%d",
                user_id, ", ".join(synced_channels),
                total_videos_created, analytics_synced
            )

            return {
                "status": "success",
                "channels": synced_channels,
                "videos_created": total_videos_created,
                "analytics_synced": analytics_synced
            }

        except Exception as e:
            db.rollback()
            logger.error(
                "Sync failure for user_id=%d: %s",
                user_id, str(e)
            )
            raise
