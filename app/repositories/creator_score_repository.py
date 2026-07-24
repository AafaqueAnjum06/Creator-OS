from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.creator_score import CreatorScore


class CreatorScoreRepository:
    @staticmethod
    def get_by_user_id(db: Session, user_id: int) -> CreatorScore | None:
        return (
            db.query(CreatorScore)
            .filter(CreatorScore.user_id == user_id)
            .first()
        )

    @staticmethod
    def upsert(
        db: Session,
        user_id: int,
        score: float,
        consistency_score: float,
        growth_score: float,
        engagement_score: float,
        performance_score: float = 0.0,
        content_intelligence_score: float = 0.0,
    ) -> CreatorScore:
        existing = (
            db.query(CreatorScore)
            .filter(CreatorScore.user_id == user_id)
            .first()
        )
        if existing:
            existing.score = score
            existing.consistency_score = consistency_score
            existing.growth_score = growth_score
            existing.engagement_score = engagement_score
            existing.performance_score = performance_score
            existing.content_intelligence_score = content_intelligence_score
            db.flush()
            return existing
        cs = CreatorScore(
            user_id=user_id,
            score=score,
            consistency_score=consistency_score,
            growth_score=growth_score,
            engagement_score=engagement_score,
            performance_score=performance_score,
            content_intelligence_score=content_intelligence_score,
        )
        db.add(cs)
        db.flush()
        return cs

    @staticmethod
    def get_all_ranked(db: Session, limit: int = 100) -> list[CreatorScore]:
        return (
            db.query(CreatorScore)
            .order_by(desc(CreatorScore.score))
            .limit(limit)
            .all()
        )
