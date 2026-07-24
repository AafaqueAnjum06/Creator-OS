from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_decision_scores import CreatorDecisionScores


class CreatorDecisionScoresRepository:

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
    ) -> CreatorDecisionScores | None:
        return (
            db.query(CreatorDecisionScores)
            .filter(CreatorDecisionScores.creator_id == creator_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        *,
        creator_id: int,
        scores: dict | None = None,
    ) -> CreatorDecisionScores:
        existing = CreatorDecisionScoresRepository.get_by_creator_id(
            db, creator_id,
        )

        if existing:
            if scores is not None:
                existing.scores = scores
            existing.computed_at = datetime.now(timezone.utc).replace(tzinfo=None)
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.flush()
            db.refresh(existing)
            return existing

        record = CreatorDecisionScores(
            creator_id=creator_id,
            scores=scores or {},
            computed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)
        db.flush()
        db.refresh(record)
        return record

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorDecisionScores).filter(
            CreatorDecisionScores.creator_id == creator_id,
        ).delete()
        db.flush()
