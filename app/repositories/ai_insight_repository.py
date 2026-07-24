from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.ai_insight import AIInsight


class AIInsightRepository:

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int
    ) -> list[AIInsight]:

        return (
            db.query(AIInsight)
            .filter(AIInsight.user_id == user_id)
            .order_by(AIInsight.priority.asc(), AIInsight.created_at.desc())
            .all()
        )

    @staticmethod
    def get_latest_batch(
        db: Session,
        user_id: int,
    ) -> list[AIInsight]:
        max_created = (
            db.query(func.max(AIInsight.created_at))
            .filter(AIInsight.user_id == user_id)
            .scalar()
        )
        if max_created is None:
            return []
        results = (
            db.query(AIInsight)
            .filter(
                AIInsight.user_id == user_id,
                AIInsight.created_at >= max_created - timedelta(seconds=5),
            )
            .order_by(AIInsight.priority.asc())
            .all()
        )
        logger.info(
            "get_latest_batch(insights) for user_id=%d returned %d insights (window up to %s)",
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
                AIInsight.created_at,
                func.count(AIInsight.id).label("cnt"),
            )
            .filter(AIInsight.user_id == user_id)
            .group_by(AIInsight.created_at)
            .order_by(AIInsight.created_at.desc())
            .all()
        )
        return [
            {"created_at": row.created_at, "insight_count": row.cnt}
            for row in sub
        ]

    @staticmethod
    def get_by_user_id_and_type(
        db: Session,
        user_id: int,
        insight_type: str,
    ) -> list[AIInsight]:

        return (
            db.query(AIInsight)
            .filter(
                AIInsight.user_id == user_id,
                AIInsight.type == insight_type,
            )
            .order_by(AIInsight.priority.asc(), AIInsight.created_at.desc())
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        insight_type: str,
        title: str,
        description: str,
        priority: str = "medium",
        confidence: float = 0.0,
        source: str = "deterministic",
        metadata_json: dict | None = None,
    ) -> AIInsight:

        insight = AIInsight(
            user_id=user_id,
            type=insight_type,
            title=title,
            description=description,
            priority=priority,
            confidence=confidence,
            source=source,
            metadata_json=metadata_json or {},
        )

        db.add(insight)
        db.flush()
        db.refresh(insight)

        return insight

    @staticmethod
    def delete_by_user_id(
        db: Session,
        user_id: int,
    ):
        db.query(AIInsight).filter(
            AIInsight.user_id == user_id
        ).delete()
        db.flush()
