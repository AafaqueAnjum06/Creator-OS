from sqlalchemy.orm import Session

from app.models.channel import Channel


class ChannelRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        channel_id: int
    ) -> Channel | None:

        return (
            db.query(Channel)
            .filter(Channel.id == channel_id)
            .first()
        )

    @staticmethod
    def get_by_youtube_channel_id(
        db: Session,
        youtube_channel_id: str
    ) -> Channel | None:

        return (
            db.query(Channel)
            .filter(
                Channel.youtube_channel_id == youtube_channel_id
            )
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int
    ) -> Channel | None:

        return (
            db.query(Channel)
            .filter(Channel.user_id == user_id)
            .first()
        )

    @staticmethod
    def get_all_by_user_id(
        db: Session,
        user_id: int
    ) -> list[Channel]:

        return (
            db.query(Channel)
            .filter(Channel.user_id == user_id)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        youtube_channel_id: str,
        title: str,
        description: str | None,
        thumbnail_url: str | None,
        subscriber_count: int,
        video_count: int,
        view_count: int,
        user_id: int
    ) -> Channel:

        channel = Channel(
            youtube_channel_id=youtube_channel_id,
            title=title,
            description=description,
            thumbnail_url=thumbnail_url,
            subscriber_count=subscriber_count,
            video_count=video_count,
            view_count=view_count,
            user_id=user_id
        )

        db.add(channel)
        db.flush()
        db.refresh(channel)

        return channel
    
    @staticmethod
    def update(
        db: Session,
        channel: Channel,
        *,
        title: str,
        description: str | None,
        thumbnail_url: str | None,
        subscriber_count: int,
        video_count: int,
        view_count: int
    ):

        channel.title = title
        channel.description = description
        channel.thumbnail_url = thumbnail_url

        channel.subscriber_count = subscriber_count
        channel.video_count = video_count
        channel.view_count = view_count

        db.flush()
        db.refresh(channel)

        return channel

    @staticmethod
    def delete(
        db: Session,
        channel: Channel
    ) -> None:
        db.delete(channel)
        db.flush()
