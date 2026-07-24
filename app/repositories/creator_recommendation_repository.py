from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_recommendation import CreatorRecommendation


class CreatorRecommendationRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        recommendation_id: int,
    ) -> CreatorRecommendation | None:
        return (
            db.query(CreatorRecommendation)
            .filter(CreatorRecommendation.id == recommendation_id)
            .first()
        )

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
        limit: int = 100,
    ) -> list[CreatorRecommendation]:
        return (
            db.query(CreatorRecommendation)
            .filter(CreatorRecommendation.creator_id == creator_id)
            .order_by(CreatorRecommendation.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_creator_and_status(
        db: Session,
        creator_id: int,
        status: str,
        limit: int = 50,
    ) -> list[CreatorRecommendation]:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == status,
            )
            .order_by(CreatorRecommendation.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_experiment_id(
        db: Session,
        experiment_id: int,
    ) -> CreatorRecommendation | None:
        return (
            db.query(CreatorRecommendation)
            .filter(CreatorRecommendation.experiment_id == experiment_id)
            .first()
        )

    @staticmethod
    def get_pending_recommendations(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorRecommendation]:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "generated",
            )
            .order_by(CreatorRecommendation.confidence_score.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_accepted_recommendations(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorRecommendation]:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "accepted",
            )
            .order_by(CreatorRecommendation.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_completed_recommendations(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorRecommendation]:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "completed",
            )
            .order_by(CreatorRecommendation.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        creator_id: int,
        recommendation_type: str,
        title: str,
        source_knowledge_ids: list | None = None,
        description: str | None = None,
        reasoning: str | None = None,
        expected_outcome: dict | None = None,
        confidence_score: float = 0.0,
        status: str = "generated",
    ) -> CreatorRecommendation:
        recommendation = CreatorRecommendation(
            creator_id=creator_id,
            recommendation_type=recommendation_type,
            title=title,
            source_knowledge_ids=source_knowledge_ids or [],
            description=description,
            reasoning=reasoning,
            expected_outcome=expected_outcome or {},
            confidence_score=confidence_score,
            status=status,
        )
        db.add(recommendation)
        db.flush()
        db.refresh(recommendation)
        return recommendation

    @staticmethod
    def update(
        db: Session,
        recommendation: CreatorRecommendation,
        *,
        title: str | None = None,
        description: str | None = None,
        reasoning: str | None = None,
        expected_outcome: dict | None = None,
        confidence_score: float | None = None,
        status: str | None = None,
        experiment_id: int | None = None,
    ) -> CreatorRecommendation:
        if title is not None:
            recommendation.title = title
        if description is not None:
            recommendation.description = description
        if reasoning is not None:
            recommendation.reasoning = reasoning
        if expected_outcome is not None:
            recommendation.expected_outcome = expected_outcome
        if confidence_score is not None:
            recommendation.confidence_score = confidence_score
        if status is not None:
            recommendation.status = status
        if experiment_id is not None:
            recommendation.experiment_id = experiment_id
        recommendation.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.flush()
        db.refresh(recommendation)
        return recommendation

    @staticmethod
    def delete(
        db: Session,
        recommendation: CreatorRecommendation,
    ):
        db.delete(recommendation)
        db.flush()

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorRecommendation).filter(
            CreatorRecommendation.creator_id == creator_id,
        ).delete()
        db.flush()

    @staticmethod
    def count_by_creator_and_type(
        db: Session,
        creator_id: int,
        recommendation_type: str,
    ) -> int:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.recommendation_type == recommendation_type,
            )
            .count()
        )

    @staticmethod
    def count_by_creator_and_status(
        db: Session,
        creator_id: int,
        status: str,
    ) -> int:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == status,
            )
            .count()
        )

    @staticmethod
    def count_completed_success(
        db: Session,
        creator_id: int,
    ) -> int:
        return (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "completed",
            )
            .count()
        )

    @staticmethod
    def get_success_rate(
        db: Session,
        creator_id: int,
    ) -> float:
        total_completed = (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status.in_(["completed", "rejected"]),
            )
            .count()
        )
        if total_completed == 0:
            return 0.0
        completed = (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "completed",
            )
            .count()
        )
        return completed / total_completed if total_completed > 0 else 0.0
