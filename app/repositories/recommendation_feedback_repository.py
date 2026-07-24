from sqlalchemy.orm import Session

from app.models.recommendation_feedback import RecommendationFeedback


class RecommendationFeedbackRepository:

    @staticmethod
    def create(
        db: Session,
        *,
        recommendation_id: int,
        user_id: int,
        feedback_type: str,
        related_video_id: str | None = None,
        result_metrics: str | None = None,
    ) -> RecommendationFeedback:
        fb = RecommendationFeedback(
            recommendation_id=recommendation_id,
            user_id=user_id,
            feedback_type=feedback_type,
            related_video_id=related_video_id,
            result_metrics=result_metrics,
        )
        db.add(fb)
        db.flush()
        db.refresh(fb)
        return fb

    @staticmethod
    def get_by_recommendation_and_user(
        db: Session,
        recommendation_id: int,
        user_id: int,
    ) -> RecommendationFeedback | None:
        return (
            db.query(RecommendationFeedback)
            .filter(
                RecommendationFeedback.recommendation_id == recommendation_id,
                RecommendationFeedback.user_id == user_id,
            )
            .first()
        )

    @staticmethod
    def update(
        db: Session,
        fb: RecommendationFeedback,
        *,
        feedback_type: str,
        related_video_id: str | None = None,
        result_metrics: str | None = None,
    ) -> RecommendationFeedback:
        fb.feedback_type = feedback_type
        if related_video_id is not None:
            fb.related_video_id = related_video_id
        if result_metrics is not None:
            fb.result_metrics = result_metrics
        db.flush()
        db.refresh(fb)
        return fb

    @staticmethod
    def get_by_recommendation(
        db: Session,
        recommendation_id: int,
        user_id: int | None = None,
    ) -> list[RecommendationFeedback]:
        query = (
            db.query(RecommendationFeedback)
            .filter(
                RecommendationFeedback.recommendation_id == recommendation_id,
            )
        )
        if user_id is not None:
            query = query.filter(RecommendationFeedback.user_id == user_id)
        return (
            query
            .order_by(RecommendationFeedback.created_at.desc())
            .all()
        )

    @staticmethod
    def get_by_user(
        db: Session,
        user_id: int,
        limit: int = 100,
    ) -> list[RecommendationFeedback]:
        return (
            db.query(RecommendationFeedback)
            .filter(RecommendationFeedback.user_id == user_id)
            .order_by(RecommendationFeedback.created_at.desc())
            .limit(limit)
            .all()
        )
