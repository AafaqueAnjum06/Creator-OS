from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.repositories.video_repository import (
    VideoRepository
)
from app.models.video import Video

from app.core.logger import logger


def _parse_video_item(item: dict) -> dict:
    snippet = item["snippet"]
    return {
        "youtube_video_id": snippet["resourceId"]["videoId"],
        "title": snippet["title"],
        "description": snippet["description"],
        "published_at": datetime.fromisoformat(
            snippet["publishedAt"].replace("Z", "+00:00")
        ),
        "thumbnail_url": snippet["thumbnails"]["high"]["url"],
    }


class VideoSyncService:

    @staticmethod
    def sync_videos(
        db: Session,
        channel,
        youtube_items: list
    ):

        created_count = 0
        updated_count = 0
        video_ids = [
            item["snippet"]["resourceId"]["videoId"]
            for item in youtube_items
        ]

        existing_rows = {
            row[0]: row[1]
            for row in db.query(
                Video.youtube_video_id, Video.id
            )
            .filter(Video.youtube_video_id.in_(video_ids))
            .all()
        }

        existing_video_map = {}
        if existing_rows:
            for v in (
                db.query(Video)
                .filter(Video.id.in_(existing_rows.values()))
                .all()
            ):
                existing_video_map[v.id] = v

        for item in youtube_items:
            parsed = _parse_video_item(item)
            vid = parsed["youtube_video_id"]

            existing_id = existing_rows.get(vid)
            if existing_id is not None:
                video = existing_video_map.get(existing_id)
                if video:
                    VideoRepository.update(
                        db=db,
                        video=video,
                        title=parsed["title"],
                        description=parsed["description"],
                        thumbnail_url=parsed["thumbnail_url"],
                    )
                    updated_count += 1
                continue

            try:
                with db.begin_nested():
                    VideoRepository.create(
                        db=db,
                        youtube_video_id=vid,
                        title=parsed["title"],
                        description=parsed["description"],
                        published_at=parsed["published_at"],
                        thumbnail_url=parsed["thumbnail_url"],
                        channel_id=channel.id,
                    )
                created_count += 1
            except IntegrityError:
                continue

        db.commit()

        logger.info(
            "Video sync complete: channel_id=%d, "
            "videos_created=%d, videos_updated=%d",
            channel.id, created_count, updated_count
        )

        return {"created": created_count, "updated": updated_count, "total": len(youtube_items)}