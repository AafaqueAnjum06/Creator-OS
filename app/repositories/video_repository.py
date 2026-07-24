from sqlalchemy.orm import Session

from app.models.video import Video


class VideoRepository:

    @staticmethod
    def get_by_youtube_video_id(
        db: Session,
        youtube_video_id: str
    ) -> Video | None:

        return (
            db.query(Video)
            .filter(
                Video.youtube_video_id == youtube_video_id
            )
            .first()
        )

    @staticmethod
    def get_by_channel_id(
        db: Session,
        channel_id: int
    ):

        return (
            db.query(Video)
            .filter(
                Video.channel_id == channel_id
            )
            .all()
        )

    @staticmethod
    def get_existing_video_ids_for_channel(
        db: Session,
        channel_id: int,
    ) -> set[str]:
        rows = (
            db.query(Video.youtube_video_id)
            .filter(Video.channel_id == channel_id)
            .all()
        )
        return {row[0] for row in rows}

    @staticmethod
    def create(
        db: Session,
        *,
        youtube_video_id: str,
        title: str,
        description: str | None,
        published_at,
        thumbnail_url: str | None,
        channel_id: int
    ) -> Video:

        video = Video(
            youtube_video_id=youtube_video_id,
            title=title,
            description=description,
            published_at=published_at,
            thumbnail_url=thumbnail_url,
            channel_id=channel_id
        )

        db.add(video)
        db.flush()
        db.refresh(video)

        return video

    @staticmethod
    def update(
        db: Session,
        video: Video,
        *,
        title: str | None = None,
        description: str | None = None,
        thumbnail_url: str | None = None,
    ) -> Video:
        changed = False
        if title is not None and video.title != title:
            video.title = title
            changed = True
        if description is not None and video.description != description:
            video.description = description
            changed = True
        if thumbnail_url is not None and video.thumbnail_url != thumbnail_url:
            video.thumbnail_url = thumbnail_url
            changed = True
        if changed:
            db.flush()
            db.refresh(video)
        return video
