import time
from functools import wraps
from sqlalchemy.orm import Session

from app.repositories.system_metric_repository import SystemMetricRepository
from app.core.logger import logger


def track_api_time(db: Session, endpoint: str, elapsed_ms: float) -> None:
    try:
        SystemMetricRepository.record(db, f"api.{endpoint}.response_time_ms", elapsed_ms)
        SystemMetricRepository.record(db, "api.request_count", 1)
        db.flush()
    except Exception as e:
        logger.error("Failed to track API metric: %s", str(e))


def track_api_error(db: Session, endpoint: str) -> None:
    try:
        SystemMetricRepository.record(db, "api.error_count", 1)
        SystemMetricRepository.record(db, f"api.{endpoint}.error_count", 1)
        db.flush()
    except Exception as e:
        logger.error("Failed to track API error metric: %s", str(e))


def track_llm_call(db: Session, provider: str, success: bool) -> None:
    try:
        SystemMetricRepository.record(db, f"llm.{provider}.call_count", 1)
        if not success:
            SystemMetricRepository.record(db, f"llm.{provider}.failure_count", 1)
            SystemMetricRepository.record(db, "llm.total_failure_count", 1)
        db.flush()
    except Exception as e:
        logger.error("Failed to track LLM metric: %s", str(e))


def track_job_duration(db: Session, job_type: str, elapsed_ms: float) -> None:
    try:
        SystemMetricRepository.record(
            db, f"job.{job_type}.duration_ms", elapsed_ms
        )
        db.flush()
    except Exception as e:
        logger.error("Failed to track job duration metric: %s", str(e))


def track_sync_duration(db: Session, elapsed_ms: float) -> None:
    track_job_duration(db, "sync", elapsed_ms)


def track_analysis_duration(db: Session, elapsed_ms: float) -> None:
    track_job_duration(db, "analysis", elapsed_ms)


class MetricsService:
    @staticmethod
    def get_all_metric_names(db: Session) -> list[str]:
        return SystemMetricRepository.get_all_metric_names(db)

    @staticmethod
    def get_metric(db: Session, metric_name: str, limit: int = 100) -> list[dict]:
        entries = SystemMetricRepository.get_by_name(db, metric_name, limit)
        return [
            {
                "metric_name": e.metric_name,
                "metric_value": e.metric_value,
                "created_at": e.created_at,
            }
            for e in entries
        ]

    @staticmethod
    def get_dashboard(db: Session) -> dict:
        names = SystemMetricRepository.get_all_metric_names(db)
        metrics = {}
        for name in names:
            latest = SystemMetricRepository.get_latest_by_name(db, name)
            if latest:
                metrics[name] = latest.metric_value
        return {
            "metrics": metrics,
            "total_metrics": len(names),
        }
