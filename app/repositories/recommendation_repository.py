from datetime import datetime, timedelta, timezone

from sqlalchemy import and_
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.recommendation import Recommendation
from app.models.recommendation_feedback import RecommendationFeedback


class RecommendationRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        recommendation_id: int,
    ) -> Recommendation | None:
        return (
            db.query(Recommendation)
            .filter(Recommendation.id == recommendation_id)
            .first()
        )

    @staticmethod
    def get_by_user_and_hash(
        db: Session,
        user_id: int,
        content_hash: str,
    ) -> Recommendation | None:
        return (
            db.query(Recommendation)
            .filter(
                Recommendation.user_id == user_id,
                Recommendation.content_hash == content_hash,
            )
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int
    ) -> list[Recommendation]:

        return (
            db.query(Recommendation)
            .filter(Recommendation.user_id == user_id)
            .order_by(Recommendation.confidence.desc(), Recommendation.created_at.desc())
            .all()
        )

    @staticmethod
    def get_latest_batch(
        db: Session,
        user_id: int,
        exclude_negative_feedback: bool = True,
    ) -> list[Recommendation]:
        max_created = (
            db.query(func.max(Recommendation.created_at))
            .filter(Recommendation.user_id == user_id)
            .scalar()
        )
        if max_created is None:
            return []

        query = (
            db.query(Recommendation)
            .filter(
                Recommendation.user_id == user_id,
                Recommendation.created_at >= max_created - timedelta(seconds=5),
            )
        )

        if exclude_negative_feedback:
            query = (
                query.outerjoin(
                    RecommendationFeedback,
                    and_(
                        RecommendationFeedback.recommendation_id == Recommendation.id,
                        RecommendationFeedback.user_id == user_id,
                    )
                )
                .filter(
                    (RecommendationFeedback.feedback_type == None) |
                    (RecommendationFeedback.feedback_type.notin_(["not_useful", "applied"]))
                )
            )

        results = (
            query
            .order_by(Recommendation.confidence.desc())
            .all()
        )
        logger.info(
            "get_latest_batch(recommendations) for user_id=%d returned %d recommendations (window up to %s)",
            user_id, len(results), max_created,
        )
        return results

    @staticmethod
    def get_batches(
        db: Session,
        user_id: int,
    ) -> list[dict]:
        sub = (
            db.query(
                Recommendation.created_at,
                func.count(Recommendation.id).label("cnt"),
            )
            .filter(Recommendation.user_id == user_id)
            .group_by(Recommendation.created_at)
            .order_by(Recommendation.created_at.desc())
            .all()
        )
        return [
            {"created_at": row.created_at, "rec_count": row.cnt}
            for row in sub
        ]

    @staticmethod
    def get_by_type(
        db: Session,
        user_id: int,
        recommendation_type: str,
    ) -> list[Recommendation]:

        return (
            db.query(Recommendation)
            .filter(
                Recommendation.user_id == user_id,
                Recommendation.recommendation_type == recommendation_type,
            )
            .order_by(Recommendation.confidence.desc(), Recommendation.created_at.desc())
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        recommendation_type: str,
        content: str,
        content_hash: str | None = None,
        confidence: float = 0.0,
    ) -> Recommendation:
        if content_hash is None:
            content_hash = Recommendation.compute_hash(recommendation_type, content)

        recommendation = Recommendation(
            user_id=user_id,
            recommendation_type=recommendation_type,
            content=content,
            content_hash=content_hash,
            confidence=confidence,
        )

        db.add(recommendation)
        db.flush()
        db.refresh(recommendation)

        return recommendation

    @staticmethod
    def delete_by_user_id(
        db: Session,
        user_id: int,
    ):
        db.query(Recommendation).filter(
            Recommendation.user_id == user_id
        ).delete()
        db.flush()
