from sqlalchemy.orm import Session

from app.models.video_analytics_snapshot import (
    VideoAnalyticsSnapshot
)


class SnapshotRepository:

    @staticmethod
    def create(
        db: Session,
        *,
        video_id: int,
        views: int,
        likes: int,
        comments: int
    ):

        snapshot = VideoAnalyticsSnapshot(
            video_id=video_id,
            views=views,
            likes=likes,
            comments=comments
        )

        db.add(snapshot)
        db.flush()
        db.refresh(snapshot)

        return snapshot
    
    @staticmethod
    def get_latest_by_video_id(
        db: Session,
        video_id: int
    ):

        return (
            db.query(VideoAnalyticsSnapshot)
            .filter(
                VideoAnalyticsSnapshot.video_id == video_id
            )
            .order_by(
                VideoAnalyticsSnapshot.fetched_at.desc()
            )
            .first()
        )
    
    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
    ):
        from app.models.video import Video
        from app.models.channel import Channel
        video_ids = (
            db.query(Video.id)
            .join(Channel, Video.channel_id == Channel.id)
            .filter(Channel.user_id == user_id)
            .all()
        )
        if not video_ids:
            return []
        video_ids_list = [v[0] for v in video_ids]
        return (
            db.query(VideoAnalyticsSnapshot)
            .filter(VideoAnalyticsSnapshot.video_id.in_(video_ids_list))
            .all()
        )

    @staticmethod
    def get_by_video_id(
        db: Session,
        video_id: int
    ):

        return (
            db.query(
                VideoAnalyticsSnapshot
            )
            .filter(
                VideoAnalyticsSnapshot.video_id
                == video_id
            )
            .order_by(
                VideoAnalyticsSnapshot.fetched_at
                .desc()
            )
            .all()
        )
