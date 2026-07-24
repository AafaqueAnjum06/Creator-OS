from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.creator_profile import CreatorProfile


class CreatorProfileRepository:

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
    ) -> CreatorProfile | None:
        return (
            db.query(CreatorProfile)
            .filter(CreatorProfile.user_id == user_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        *,
        user_id: int,
        summary: str | None = None,
        strengths: str | None = None,
        weaknesses: str | None = None,
        opportunities: str | None = None,
        risks: str | None = None,
    ) -> CreatorProfile:
        existing = CreatorProfileRepository.get_by_user_id(db, user_id)
        if existing:
            if summary is not None:
                existing.summary = summary
            if strengths is not None:
                existing.strengths = strengths
            if weaknesses is not None:
                existing.weaknesses = weaknesses
            if opportunities is not None:
                existing.opportunities = opportunities
            if risks is not None:
                existing.risks = risks
            existing.generated_at = datetime.now(timezone.utc).replace(tzinfo=None)
            db.flush()
            db.refresh(existing)
            return existing

        profile = CreatorProfile(
            user_id=user_id,
            summary=summary,
            strengths=strengths,
            weaknesses=weaknesses,
            opportunities=opportunities,
            risks=risks,
        )
        db.add(profile)
        db.flush()
        db.refresh(profile)
        return profile

    @staticmethod
    def delete_by_user_id(
        db: Session,
        user_id: int,
    ):
        db.query(CreatorProfile).filter(
            CreatorProfile.user_id == user_id
        ).delete()
        db.flush()
