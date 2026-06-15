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

        response = (
            YouTubeService.get_video_statistics(
                access_token,
                list(video_map.keys())
            )
        )

        synced_count = 0

        for item in response["items"]:

            youtube_video_id = item["id"]

            video = video_map[
                youtube_video_id
            ]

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

        return synced_count
    
    