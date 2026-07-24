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

from app.services.sync_pipeline import (
    execute_sync_pipeline,
    finalize_sync_pipeline,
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
            existing_channels = ChannelRepository.get_all_by_user_id(db, user_id)
            demo_channels = [c for c in existing_channels if c.is_demo]
            non_demo_channels = [c for c in existing_channels if not c.is_demo]

            synced_channels = []
            synced_channel_objects = []
            total_videos_created = 0
            analytics_synced = 0

            if non_demo_channels or not existing_channels:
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

                pipeline_result = execute_sync_pipeline(
                    db, user_id, access_token,
                )

                synced_channels = pipeline_result["channels"]
                synced_channel_objects = pipeline_result["channel_objects"]
                total_videos_created = pipeline_result["videos_created"]
                analytics_synced = pipeline_result["analytics_synced"]

            for channel in demo_channels:
                channel.last_synced_at = datetime.now(timezone.utc)
                db.flush()
                synced_channels.append(channel.title)
                synced_channel_objects.append(channel)

            finalize_sync_pipeline(
                db, synced_channel_objects, user_id,
            )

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
