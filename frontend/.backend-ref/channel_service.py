from sqlalchemy.orm import Session

from app.repositories.channel_repository import (
    ChannelRepository
)


class ChannelService:

    @staticmethod
    def get_or_create_channel(
        db: Session,
        user_id: int,
        channel_data: dict
    ):

        youtube_channel_id = channel_data["id"]

        existing = (
            ChannelRepository.get_by_youtube_channel_id(
                db,
                youtube_channel_id
            )
        )

        snippet = channel_data["snippet"]
        statistics = channel_data["statistics"]

        if existing:

            return ChannelRepository.update(
                db=db,
                channel=existing,
                title=snippet["title"],
                description=snippet.get("description"),
                thumbnail_url=snippet["thumbnails"]["high"]["url"],
                subscriber_count=int(
                    statistics.get(
                        "subscriberCount",
                        0
                    )
                ),
                video_count=int(
                    statistics.get(
                        "videoCount",
                        0
                    )
                ),
                view_count=int(
                    statistics.get(
                        "viewCount",
                        0
                    )
                )
            )

        return ChannelRepository.create(
            db=db,
            youtube_channel_id=youtube_channel_id,
            title=snippet["title"],
            description=snippet.get("description"),
            thumbnail_url=snippet["thumbnails"]["high"]["url"],
            subscriber_count=int(
                statistics.get(
                    "subscriberCount",
                    0
                )
            ),
            video_count=int(
                statistics.get(
                    "videoCount",
                    0
                )
            ),
            view_count=int(
                statistics.get(
                    "viewCount",
                    0
                )
            ),
            user_id=user_id
        )