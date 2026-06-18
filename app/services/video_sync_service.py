from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.repositories.video_repository import (
    VideoRepository
)
from app.models.video import Video

from app.core.logger import logger


class VideoSyncService:

    @staticmethod
    def sync_videos(
        db: Session,
        channel,
        youtube_items: list
    ):

        created_count = 0
        video_ids = [
            item["snippet"]["resourceId"]["videoId"]
            for item in youtube_items
        ]

        existing_ids = set(
            row[0] for row in
            db.query(Video.youtube_video_id)
            .filter(Video.youtube_video_id.in_(video_ids))
            .all()
        )

        new_items = [
            item for item in youtube_items
            if item["snippet"]["resourceId"]["videoId"] not in existing_ids
        ]

        for item in new_items:
            snippet = item["snippet"]
            video_id = snippet["resourceId"]["videoId"]

            try:
                VideoRepository.create(
                    db=db,
                    youtube_video_id=video_id,
                    title=snippet["title"],
                    description=snippet["description"],
                    published_at=datetime.fromisoformat(
                        snippet["publishedAt"].replace(
                            "Z",
                            "+00:00"
                        )
                    ),
                    thumbnail_url=(
                        snippet["thumbnails"]
                        ["high"]
                        ["url"]
                    ),
                    channel_id=channel.id
                )

                created_count += 1
            except IntegrityError:
                db.rollback()
                continue

        db.commit()

        logger.info(
            "Video sync complete: channel_id=%d, "
            "videos_created=%d",
            channel.id, created_count
        )

        return created_count