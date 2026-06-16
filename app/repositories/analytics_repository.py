from sqlalchemy.orm import Session

from app.models.video_analytics import (
    VideoAnalytics
)


class AnalyticsRepository:

    @staticmethod
    def get_by_video_id(
        db: Session,
        video_id: int
    ) -> VideoAnalytics | None:

        return (
            db.query(VideoAnalytics)
            .filter(
                VideoAnalytics.video_id == video_id
            )
            .first()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        views: int,
        likes: int,
        comments: int,
        video_id: int
    ) -> VideoAnalytics:

        analytics = VideoAnalytics(
            views=views,
            likes=likes,
            comments=comments,
            video_id=video_id
        )

        db.add(analytics)
        db.commit()
        db.refresh(analytics)

        return analytics

    @staticmethod
    def update(
        db: Session,
        analytics: VideoAnalytics,
        *,
        views: int,
        likes: int,
        comments: int
    ) -> VideoAnalytics:

        analytics.views = views
        analytics.likes = likes
        analytics.comments = comments

        db.commit()
        db.refresh(analytics)

        return analytics
    
    @staticmethod
    def get_all(
        db: Session
    ):
        return db.query(
            VideoAnalytics
        ).all()