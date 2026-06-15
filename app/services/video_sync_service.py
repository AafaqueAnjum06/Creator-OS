from datetime import datetime

from sqlalchemy.orm import Session

from app.repositories.video_repository import (
    VideoRepository
)


class VideoSyncService:

    @staticmethod
    def sync_videos(
        db: Session,
        channel,
        youtube_response
    ):

        created_count = 0

        for item in youtube_response["items"]:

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

        return created_count