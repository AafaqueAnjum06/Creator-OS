from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_profile_intelligence import CreatorProfileIntelligence


class CreatorProfileIntelligenceRepository:

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
    ) -> CreatorProfileIntelligence | None:
        return (
            db.query(CreatorProfileIntelligence)
            .filter(CreatorProfileIntelligence.creator_id == creator_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        *,
        creator_id: int,
        profile_data: dict | None = None,
        confidence_score: float = 0.0,
        knowledge_count: int = 0,
    ) -> CreatorProfileIntelligence:
        existing = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, creator_id,
        )

        if existing:
            if profile_data is not None:
                existing.profile_data = profile_data
            existing.confidence_score = confidence_score
            existing.knowledge_count = knowledge_count
            existing.last_updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.flush()
            db.refresh(existing)
            return existing

        profile = CreatorProfileIntelligence(
            creator_id=creator_id,
            profile_data=profile_data or {},
            confidence_score=confidence_score,
            knowledge_count=knowledge_count,
            last_updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(profile)
        db.flush()
        db.refresh(profile)
        return profile

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorProfileIntelligence).filter(
            CreatorProfileIntelligence.creator_id == creator_id,
        ).delete()
        db.flush()
