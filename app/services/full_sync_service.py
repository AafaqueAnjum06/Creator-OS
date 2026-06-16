from sqlalchemy.orm import Session

from app.repositories.user_repository import (
    UserRepository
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


class FullSyncService:

    @staticmethod
    def sync_user(
        db: Session,
        user_id: int
    ):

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

        channel_data = (
            channel_response["items"][0]
        )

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

        videos_response = (
            YouTubeService.get_videos_from_playlist(
                access_token,
                playlist_id
            )
        )

        videos_created = (
            VideoSyncService.sync_videos(
                db=db,
                channel=channel,
                youtube_response=videos_response
            )
        )

        analytics_synced = (
            SyncService.sync_analytics(
                db=db,
                user_id=user_id
            )
        )

        return {
            "status": "success",
            "channel": channel.title,
            "videos_created": videos_created,
            "analytics_synced": analytics_synced
        }