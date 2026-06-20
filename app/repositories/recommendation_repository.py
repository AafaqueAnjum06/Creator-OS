from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.recommendation import Recommendation


class RecommendationRepository:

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
    ) -> list[Recommendation]:
        from sqlalchemy import func
        sub = (
            db.query(
                func.max(Recommendation.created_at).label("max_created")
            )
            .filter(Recommendation.user_id == user_id)
            .scalar_subquery()
        )
        return (
            db.query(Recommendation)
            .filter(
                Recommendation.user_id == user_id,
                Recommendation.created_at == sub,
            )
            .order_by(Recommendation.confidence.desc())
            .all()
        )

    @staticmethod
    def get_batches(
        db: Session,
        user_id: int,
    ) -> list[dict]:
        from sqlalchemy import func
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
        confidence: float = 0.0,
    ) -> Recommendation:

        recommendation = Recommendation(
            user_id=user_id,
            recommendation_type=recommendation_type,
            content=content,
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
