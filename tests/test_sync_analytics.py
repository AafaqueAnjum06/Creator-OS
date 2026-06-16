from app.db.session import SessionLocal

from app.repositories.user_repository import (
    UserRepository
)

from app.repositories.channel_repository import (
    ChannelRepository
)

from app.repositories.video_repository import (
    VideoRepository
)

from app.services.google_token_service import (
    GoogleTokenService
)

from app.services.youtube_service import (
    YouTubeService
)

from app.services.analytics_service import (
    AnalyticsService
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

for item in response["items"]:

    youtube_video_id = item["id"]

    video = video_map[youtube_video_id]

    stats = item["statistics"]

    AnalyticsService.create_or_update(
        db=db,
        video_id=video.id,
        views=int(
            stats.get("viewCount", 0)
        ),
        likes=int(
            stats.get("likeCount", 0)
        ),
        comments=int(
            stats.get("commentCount", 0)
        )
    )

print("Analytics Sync Complete")

db.close()