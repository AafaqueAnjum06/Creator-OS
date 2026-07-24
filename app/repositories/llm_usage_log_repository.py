from datetime import datetime, timedelta, timezone

from sqlalchemy import Integer, func
from sqlalchemy.orm import Session

from app.models.llm_usage_log import LLMUsageLog


class LLMUsageLogRepository:

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int | None,
        provider: str,
        model: str,
        task_type: str,
        tokens_input: int = 0,
        tokens_output: int = 0,
        latency_ms: int = 0,
        success: bool = True,
        error: str | None = None,
    ) -> LLMUsageLog:
        log = LLMUsageLog(
            user_id=user_id,
            provider=provider,
            model=model,
            task_type=task_type,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            latency_ms=latency_ms,
            success=success,
            error=error,
        )

        db.add(log)
        db.flush()
        db.refresh(log)

        return log

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 50,
    ) -> list[LLMUsageLog]:
        return (
            db.query(LLMUsageLog)
            .filter(LLMUsageLog.user_id == user_id)
            .order_by(LLMUsageLog.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_stats_by_provider(
        db: Session,
        days: int = 30,
    ) -> list[dict]:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)
        results = (
            db.query(
                LLMUsageLog.provider,
                LLMUsageLog.model,
                func.count(LLMUsageLog.id).label("total_calls"),
                func.sum(LLMUsageLog.tokens_input).label("total_tokens_input"),
                func.sum(LLMUsageLog.tokens_output).label("total_tokens_output"),
                func.avg(LLMUsageLog.latency_ms).label("avg_latency_ms"),
                func.sum(
                    LLMUsageLog.success.cast(Integer)
                ).label("success_count"),
            )
            .filter(LLMUsageLog.created_at >= cutoff)
            .group_by(LLMUsageLog.provider, LLMUsageLog.model)
            .all()
        )

        return [
            {
                "provider": r.provider,
                "model": r.model,
                "total_calls": r.total_calls,
                "total_tokens_input": r.total_tokens_input,
                "total_tokens_output": r.total_tokens_output,
                "avg_latency_ms": float(r.avg_latency_ms) if r.avg_latency_ms else 0,
                "success_count": r.success_count,
            }
            for r in results
        ]
