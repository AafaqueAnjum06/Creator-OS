from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.repositories.channel_repository import ChannelRepository
from app.repositories.user_repository import UserRepository
from app.services.channel_service import ChannelService
from app.services.consistency_service import ConsistencyService
from app.services.google_token_service import GoogleTokenService
from app.services.historical_snapshot_service import HistoricalSnapshotService
from app.services.sync_service import SyncService
from app.services.video_sync_service import VideoSyncService
from app.services.youtube_service import YouTubeService


class DataInitializationService:

    @staticmethod
    def prepare_user_data(
        db: Session,
        user_id: int,
    ) -> dict:
        logger.info(
            "DataInitialization: preparing data for user_id=%d", user_id,
        )

        refresh_token = UserRepository.get_refresh_token(db, user_id)
        if not refresh_token:
            logger.info(
                "DataInitialization: no refresh token for user_id=%d", user_id,
            )
            return {
                "status": "no_token",
                "source": "none",
                "user_id": user_id,
                "channels": 0,
                "videos": 0,
                "analytics": 0,
                "snapshots_created": 0,
            }

        try:
            access_token = GoogleTokenService.refresh_access_token(
                refresh_token,
            )
        except Exception as e:
            logger.warning(
                "DataInitialization: token refresh failed for user_id=%d: %s",
                user_id, e,
            )
            return DataInitializationService._fallback_to_db(db, user_id)

        sync_result = DataInitializationService._attempt_youtube_sync(
            db, user_id, access_token,
        )

        if sync_result["has_data"]:
            logger.info(
                "DataInitialization: YouTube sync successful for user_id=%d, "
                "videos=%d, analytics=%d",
                user_id, sync_result["videos"], sync_result["analytics"],
            )

            snapshots_created = (
                DataInitializationService._initialize_snapshots(
                    db, user_id,
                )
            )

            return {
                "status": "synced",
                "source": "youtube",
                "user_id": user_id,
                "channels": sync_result["channels"],
                "videos": sync_result["videos"],
                "analytics": sync_result["analytics"],
                "snapshots_created": snapshots_created,
            }

        logger.info(
            "DataInitialization: YouTube sync returned no usable data for "
            "user_id=%d, falling back to database", user_id,
        )

        return DataInitializationService._fallback_to_db(db, user_id)

    @staticmethod
    def _attempt_youtube_sync(
        db: Session,
        user_id: int,
        access_token: str,
    ) -> dict:
        result = {
            "has_data": False,
            "channels": 0,
            "videos": 0,
            "analytics": 0,
        }

        try:
            channel_response = YouTubeService.get_my_channel(access_token)
            if not channel_response.get("items"):
                logger.info(
                    "DataInitialization: YouTube returned no channel for "
                    "user_id=%d", user_id,
                )
                return result

            channel_data = channel_response["items"][0]
            channel = ChannelService.get_or_create_channel(
                db=db,
                user_id=user_id,
                channel_data=channel_data,
            )
            result["channels"] = 1

            channel.last_synced_at = datetime.now(timezone.utc)
            db.flush()

        except Exception as e:
            logger.warning(
                "DataInitialization: YouTube channel fetch failed for "
                "user_id=%d: %s", user_id, e,
            )
            return result

        try:
            playlist_id = YouTubeService.get_uploads_playlist_id(
                access_token,
            )
            all_videos = YouTubeService.get_all_videos_from_playlist(
                access_token, playlist_id,
            )

            if not all_videos:
                logger.info(
                    "DataInitialization: YouTube returned 0 videos for "
                    "user_id=%d", user_id,
                )
                return result

            videos_created = VideoSyncService.sync_videos(
                db, channel, all_videos,
            )
            result["videos"] = len(all_videos)

        except Exception as e:
            logger.warning(
                "DataInitialization: YouTube video fetch failed for "
                "user_id=%d: %s", user_id, e,
            )
            return result

        try:
            analytics_synced = SyncService.sync_analytics(db, user_id)
            result["analytics"] = analytics_synced

            if analytics_synced > 0:
                result["has_data"] = True

        except Exception as e:
            logger.warning(
                "DataInitialization: YouTube analytics sync failed for "
                "user_id=%d: %s", user_id, e,
            )
            return result

        try:
            ConsistencyService.reconcile_channel_video_count(db, channel)
            db.commit()
        except Exception as e:
            logger.warning(
                "DataInitialization: consistency check failed for "
                "user_id=%d: %s", user_id, e,
            )
            db.commit()

        return result

    @staticmethod
    def _fallback_to_db(
        db: Session,
        user_id: int,
    ) -> dict:
        logger.info(
            "DataInitialization: falling back to database for user_id=%d",
            user_id,
        )

        channels = ChannelRepository.get_all_by_user_id(db, user_id)
        if not channels:
            logger.info(
                "DataInitialization: no database data for user_id=%d", user_id,
            )
            return {
                "status": "empty",
                "source": "none",
                "user_id": user_id,
                "channels": 0,
                "videos": 0,
                "analytics": 0,
                "snapshots_created": 0,
            }

        channel_ids = [c.id for c in channels]

        video_count = (
            db.query(func.count(Video.id))
            .filter(Video.channel_id.in_(channel_ids))
            .scalar()
        ) or 0

        video_ids = (
            [
                r[0] for r in
                db.query(Video.id)
                .filter(Video.channel_id.in_(channel_ids))
                .all()
            ]
            if video_count > 0
            else []
        )

        analytics_count = (
            db.query(func.count(VideoAnalytics.id))
            .filter(VideoAnalytics.video_id.in_(video_ids))
            .scalar()
        ) if video_ids else 0

        if video_count == 0 or analytics_count == 0:
            logger.info(
                "DataInitialization: incomplete database data for "
                "user_id=%d (videos=%d, analytics=%d)",
                user_id, video_count, analytics_count,
            )
            return {
                "status": "incomplete",
                "source": "database",
                "user_id": user_id,
                "channels": len(channels),
                "videos": video_count,
                "analytics": analytics_count,
                "snapshots_created": 0,
            }

        snapshots_created = (
            DataInitializationService._initialize_snapshots(db, user_id)
        )

        logger.info(
            "DataInitialization: using existing database analytics for "
            "user_id=%d (videos=%d, analytics=%d, snapshots_created=%d)",
            user_id, video_count, analytics_count, snapshots_created,
        )

        return {
            "status": "fallback",
            "source": "database",
            "user_id": user_id,
            "channels": len(channels),
            "videos": video_count,
            "analytics": analytics_count,
            "snapshots_created": snapshots_created,
        }

    @staticmethod
    def _initialize_snapshots(
        db: Session,
        user_id: int,
    ) -> int:
        channels = ChannelRepository.get_all_by_user_id(db, user_id)
        if not channels:
            return 0

        channel_ids = [c.id for c in channels]
        video_ids = [
            r[0] for r in
            db.query(Video.id)
            .filter(Video.channel_id.in_(channel_ids))
            .all()
        ]

        if not video_ids:
            return 0

        analytics_count = (
            db.query(func.count(VideoAnalytics.id))
            .filter(VideoAnalytics.video_id.in_(video_ids))
            .scalar()
        ) or 0

        if analytics_count == 0:
            return 0

        existing_snapshots = (
            db.query(func.count(VideoAnalyticsSnapshot.id))
            .filter(VideoAnalyticsSnapshot.video_id.in_(video_ids))
            .scalar()
        ) or 0

        if existing_snapshots > 0:
            logger.info(
                "DataInitialization: snapshots already exist for "
                "user_id=%d (count=%d)", user_id, existing_snapshots,
            )
            return 0

        logger.info(
            "DataInitialization: generating historical snapshots for "
            "user_id=%d", user_id,
        )

        snapshots_created = HistoricalSnapshotService.initialize_for_user(
            db, user_id,
        )

        if snapshots_created > 0:
            db.commit()
            logger.info(
                "DataInitialization: generated %d historical snapshots for "
                "user_id=%d", snapshots_created, user_id,
            )

        return snapshots_created
