from sqlalchemy.orm import Session

from app.repositories.analytics_repository import (
    AnalyticsRepository
)


class AnalyticsService:

    @staticmethod
    def create_or_update(
        db: Session,
        *,
        video_id: int,
        views: int,
        likes: int,
        comments: int
    ):

        analytics = (
            AnalyticsRepository.get_by_video_id(
                db,
                video_id
            )
        )

        if analytics:

            return AnalyticsRepository.update(
                db,
                analytics,
                views=views,
                likes=likes,
                comments=comments
            )

        return AnalyticsRepository.create(
            db,
            views=views,
            likes=likes,
            comments=comments,
            video_id=video_id
        )