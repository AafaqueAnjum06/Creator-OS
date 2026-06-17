from datetime import datetime

from sqlalchemy.orm import Session

from app.repositories.video_repository import (
    VideoRepository
)

from app.core.logger import logger


class VideoSyncService:

    @staticmethod
    def sync_videos(
        db: Session,
        channel,
        youtube_items: list
    ):

        created_count = 0

        for item in youtube_items:

            snippet = item["snippet"]

            video_id = (
                snippet["resourceId"]["videoId"]
            )

            existing_video = (
                VideoRepository.get_by_youtube_video_id(
                    db,
                    video_id
                )
            )

            if existing_video:
                continue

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

        db.commit()

        logger.info(
            "Video sync complete: channel_id=%d, "
            "videos_created=%d",
            channel.id, created_count
        )

        return created_count