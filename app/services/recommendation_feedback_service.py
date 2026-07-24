from sqlalchemy.orm import Session

from app.repositories.recommendation_feedback_repository import (
    RecommendationFeedbackRepository,
)
from app.repositories.recommendation_repository import RecommendationRepository
from app.services.creator_memory_service import CreatorMemoryService


FEEDBACK_TYPES = frozenset({"applied", "not_useful", "remind_later"})


class RecommendationFeedbackService:

    @staticmethod
    def submit_feedback(
        db: Session,
        *,
        recommendation_id: int,
        user_id: int,
        feedback_type: str,
        related_video_id: str | None = None,
        result_metrics: dict | None = None,
    ) -> dict:
        if feedback_type not in FEEDBACK_TYPES:
            raise ValueError(
                f"Invalid feedback_type '{feedback_type}'. Must be one of: {', '.join(sorted(FEEDBACK_TYPES))}"
            )

        rec = RecommendationRepository.get_by_id(db, recommendation_id)
        if not rec:
            raise ValueError(f"Recommendation {recommendation_id} not found")

        if rec.user_id != user_id:
            raise ValueError("Recommendation does not belong to this user")

        import json
        metrics_str = json.dumps(result_metrics) if result_metrics else None

        existing = RecommendationFeedbackRepository.get_by_recommendation_and_user(
            db, recommendation_id, user_id,
        )

        if existing:
            fb = RecommendationFeedbackRepository.update(
                db,
                existing,
                feedback_type=feedback_type,
                related_video_id=related_video_id,
                result_metrics=metrics_str,
            )
        else:
            fb = RecommendationFeedbackRepository.create(
                db=db,
                recommendation_id=recommendation_id,
                user_id=user_id,
                feedback_type=feedback_type,
                related_video_id=related_video_id,
                result_metrics=metrics_str,
            )

        try:
            CreatorMemoryService.extract_memories_from_feedback(
                db,
                user_id=user_id,
                recommendation_type=rec.recommendation_type,
                feedback_type=feedback_type,
                recommendation_content=rec.content,
            )
        except Exception:
            pass

        return {
            "id": fb.id,
            "recommendation_id": fb.recommendation_id,
            "feedback_type": fb.feedback_type,
            "related_video_id": fb.related_video_id,
            "created_at": fb.created_at.isoformat() if fb.created_at else None,
        }

    @staticmethod
    def get_feedback_for_recommendation(
        db: Session,
        recommendation_id: int,
        user_id: int,
    ) -> list[dict]:
        feedbacks = RecommendationFeedbackRepository.get_by_recommendation(
            db, recommendation_id, user_id=user_id,
        )
        return [
            {
                "id": fb.id,
                "recommendation_id": fb.recommendation_id,
                "feedback_type": fb.feedback_type,
                "related_video_id": fb.related_video_id,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
            for fb in feedbacks
        ]

    @staticmethod
    def get_user_feedback_map(
        db: Session,
        user_id: int,
    ) -> dict[int, str]:
        feedbacks = RecommendationFeedbackRepository.get_by_user(db, user_id)
        return {fb.recommendation_id: fb.feedback_type for fb in feedbacks}
