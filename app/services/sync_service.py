from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService
from app.services.analytics_service import AnalyticsService

from app.services.snapshot_service import (
    SnapshotService
)

from app.core.logger import logger


class SyncService:

    @staticmethod
    def sync_analytics(
        db: Session,
        user_id: int
    ):

        refresh_token = (
            UserRepository.get_refresh_token(
                db,
                user_id
            )
        )

        access_token = (
            GoogleTokenService.refresh_access_token(
                refresh_token
            )
        )

        channel = (
            ChannelRepository.get_by_user_id(
                db,
                user_id
            )
        )

        if not channel:
            raise Exception(
                "Channel not connected"
            )

        videos = (
            VideoRepository.get_by_channel_id(
                db,
                channel.id
            )
        )

        if not videos:
            return 0

        video_map = {
            video.youtube_video_id: video
            for video in videos
        }

        video_ids = list(video_map.keys())
        all_items = YouTubeService.get_all_video_statistics(
            access_token,
            video_ids
        )

        synced_count = 0

        for item in all_items:

            youtube_video_id = item["id"]

            video = video_map.get(
                youtube_video_id
            )

            if not video:
                continue

            stats = item["statistics"]

            AnalyticsService.create_or_update(
                db=db,
                video_id=video.id,
                views=int(
                    stats.get(
                        "viewCount",
                        0
                    )
                ),
                likes=int(
                    stats.get(
                        "likeCount",
                        0
                    )
                ),
                comments=int(
                    stats.get(
                        "commentCount",
                        0
                    )
                )
            )

            SnapshotService.create_if_changed(
                db=db,
                video_id=video.id,
                views=int(
                    stats.get(
                        "viewCount",
                        0
                    )
                ),
                likes=int(
                    stats.get(
                        "likeCount",
                        0
                    )
                ),
                comments=int(
                    stats.get(
                        "commentCount",
                        0
                    )
                )
            )

            synced_count += 1

        db.commit()

        logger.info(
            "Analytics sync complete: user_id=%d, "
            "videos_synced=%d",
            user_id, synced_count
        )

        return synced_count
