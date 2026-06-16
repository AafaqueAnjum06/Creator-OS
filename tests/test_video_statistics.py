from app.db.session import SessionLocal

from app.repositories.user_repository import (
    UserRepository
)

from app.repositories.video_repository import (
    VideoRepository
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

db = SessionLocal()

user = UserRepository.get_by_email(
    db,
    "aafaqueanjum9794@gmail.com"
)

access_token = (
    GoogleTokenService.refresh_access_token(
        user.google_refresh_token
    )
)

channel = (
    ChannelRepository.get_by_user_id(
        db,
        user.id
    )
)

videos = (
    VideoRepository.get_by_channel_id(
        db,
        channel.id
    )
)

video_ids = [
    video.youtube_video_id
    for video in videos
]

response = (
    YouTubeService.get_video_statistics(
        access_token,
        video_ids
    )
)

print(response)

db.close()