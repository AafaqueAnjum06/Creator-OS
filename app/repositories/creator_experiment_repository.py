from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.creator_experiment import CreatorExperiment


class CreatorExperimentRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        experiment_id: int,
    ) -> CreatorExperiment | None:
        return (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.id == experiment_id)
            .first()
        )

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
        limit: int = 100,
    ) -> list[CreatorExperiment]:
        return (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.creator_id == creator_id)
            .order_by(CreatorExperiment.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_creator_and_status(
        db: Session,
        creator_id: int,
        status: str,
        limit: int = 50,
    ) -> list[CreatorExperiment]:
        return (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.status == status,
            )
            .order_by(CreatorExperiment.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_video_id(
        db: Session,
        video_id: int,
    ) -> list[CreatorExperiment]:
        return (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.video_id == video_id)
            .order_by(CreatorExperiment.created_at.desc())
            .all()
        )

    @staticmethod
    def get_pending_evaluation(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorExperiment]:
        return (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.status.in_(["planned", "in_progress"]),
                CreatorExperiment.video_id.isnot(None),
            )
            .order_by(CreatorExperiment.created_at.asc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_evaluated_experiments(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorExperiment]:
        return (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.status == "evaluated",
            )
            .order_by(CreatorExperiment.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        creator_id: int,
        experiment_type: str,
        hypothesis: str,
        video_id: int | None = None,
        expected_outcome: dict | None = None,
        status: str = "planned",
    ) -> CreatorExperiment:
        experiment = CreatorExperiment(
            creator_id=creator_id,
            experiment_type=experiment_type,
            hypothesis=hypothesis,
            video_id=video_id,
            expected_outcome=expected_outcome or {},
            status=status,
        )
        db.add(experiment)
        db.flush()
        db.refresh(experiment)
        return experiment

    @staticmethod
    def update(
        db: Session,
        experiment: CreatorExperiment,
        *,
        video_id: int | None = None,
        hypothesis: str | None = None,
        expected_outcome: dict | None = None,
        actual_outcome: dict | None = None,
        status: str | None = None,
        validation: str | None = None,
        confidence_score: float | None = None,
        learning_summary: str | None = None,
        evaluated_at: datetime | None = None,
    ) -> CreatorExperiment:
        if video_id is not None:
            experiment.video_id = video_id
        if hypothesis is not None:
            experiment.hypothesis = hypothesis
        if expected_outcome is not None:
            experiment.expected_outcome = expected_outcome
        if actual_outcome is not None:
            experiment.actual_outcome = actual_outcome
        if status is not None:
            experiment.status = status
        if validation is not None:
            experiment.validation = validation
        if confidence_score is not None:
            experiment.confidence_score = confidence_score
        if learning_summary is not None:
            experiment.learning_summary = learning_summary
        if evaluated_at is not None:
            experiment.evaluated_at = evaluated_at
        experiment.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.flush()
        db.refresh(experiment)
        return experiment

    @staticmethod
    def delete(
        db: Session,
        experiment: CreatorExperiment,
    ):
        db.delete(experiment)
        db.flush()

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorExperiment).filter(
            CreatorExperiment.creator_id == creator_id,
        ).delete()
        db.flush()

    @staticmethod
    def count_by_creator_and_type(
        db: Session,
        creator_id: int,
        experiment_type: str,
    ) -> int:
        return (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.experiment_type == experiment_type,
            )
            .count()
        )

    @staticmethod
    def count_by_creator_and_validation(
        db: Session,
        creator_id: int,
        validation: str,
    ) -> int:
        return (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.validation == validation,
            )
            .count()
        )
