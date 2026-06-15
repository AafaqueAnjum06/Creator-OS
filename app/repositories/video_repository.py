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
        db.commit()
        db.refresh(video)

        return video
    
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