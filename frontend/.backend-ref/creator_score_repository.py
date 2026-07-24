from sqlalchemy.orm import Session
from sqlalchemy import desc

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
        topic_score: float,
        growth_score: float,
        engagement_score: float,
    ) -> CreatorScore:
        existing = (
            db.query(CreatorScore)
            .filter(CreatorScore.user_id == user_id)
            .first()
        )
        if existing:
            existing.score = score
            existing.consistency_score = consistency_score
            existing.topic_score = topic_score
            existing.growth_score = growth_score
            existing.engagement_score = engagement_score
            db.flush()
            return existing
        cs = CreatorScore(
            user_id=user_id,
            score=score,
            consistency_score=consistency_score,
            topic_score=topic_score,
            growth_score=growth_score,
            engagement_score=engagement_score,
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
