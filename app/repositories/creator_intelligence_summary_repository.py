from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_intelligence_summary import CreatorIntelligenceSummary


class CreatorIntelligenceSummaryRepository:

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
    ) -> CreatorIntelligenceSummary | None:
        return (
            db.query(CreatorIntelligenceSummary)
            .filter(CreatorIntelligenceSummary.creator_id == creator_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        *,
        creator_id: int,
        summary_text: str,
        summary_version: str = "1.0",
        source_profile_version: str = "1.0",
        source_profile_hash: str | None = None,
        confidence_score: float = 0.0,
    ) -> CreatorIntelligenceSummary:
        existing = CreatorIntelligenceSummaryRepository.get_by_creator_id(
            db, creator_id,
        )

        if existing:
            existing.summary_text = summary_text
            existing.summary_version = summary_version
            existing.source_profile_version = source_profile_version
            existing.source_profile_hash = source_profile_hash
            existing.confidence_score = confidence_score
            existing.generated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.flush()
            db.refresh(existing)
            return existing

        summary = CreatorIntelligenceSummary(
            creator_id=creator_id,
            summary_text=summary_text,
            summary_version=summary_version,
            source_profile_version=source_profile_version,
            source_profile_hash=source_profile_hash,
            confidence_score=confidence_score,
            generated_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(summary)
        db.flush()
        db.refresh(summary)
        return summary

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorIntelligenceSummary).filter(
            CreatorIntelligenceSummary.creator_id == creator_id,
        ).delete()
        db.flush()
