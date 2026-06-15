from app.db.session import SessionLocal

from app.repositories.user_repository import UserRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService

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

playlist_id = (
    YouTubeService.get_uploads_playlist_id(
        access_token
    )
)

videos = (
    YouTubeService.get_videos_from_playlist(
        access_token,
        playlist_id
    )
)

print(videos)

db.close()