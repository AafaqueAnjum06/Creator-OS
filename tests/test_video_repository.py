from datetime import datetime

from app.db.session import SessionLocal

from app.repositories.channel_repository import (
    ChannelRepository
)

from app.repositories.video_repository import (
    VideoRepository
)

db = SessionLocal()

channel = ChannelRepository.get_by_user_id(
    db,
    1
)

video = VideoRepository.create(
    db=db,
    youtube_video_id="test123",
    title="Repository Test",
    description="Testing",
    published_at=datetime.utcnow(),
    thumbnail_url=None,
    channel_id=channel.id
)

print(video.id)
print(video.title)

db.close()