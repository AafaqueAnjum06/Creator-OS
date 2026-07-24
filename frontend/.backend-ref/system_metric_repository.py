from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.models.system_metric import SystemMetric


class SystemMetricRepository:
    @staticmethod
    def record(db: Session, metric_name: str, metric_value: float) -> SystemMetric:
        entry = SystemMetric(metric_name=metric_name, metric_value=metric_value)
        db.add(entry)
        db.flush()
        return entry

    @staticmethod
    def get_by_name(
        db: Session, metric_name: str, limit: int = 100
    ) -> list[SystemMetric]:
        return (
            db.query(SystemMetric)
            .filter(SystemMetric.metric_name == metric_name)
            .order_by(desc(SystemMetric.created_at))
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_latest_by_name(
        db: Session, metric_name: str
    ) -> SystemMetric | None:
        return (
            db.query(SystemMetric)
            .filter(SystemMetric.metric_name == metric_name)
            .order_by(desc(SystemMetric.created_at))
            .first()
        )

    @staticmethod
    def get_all_metric_names(db: Session) -> list[str]:
        results = (
            db.query(SystemMetric.metric_name)
            .distinct()
            .all()
        )
        return [r[0] for r in results]

    @staticmethod
    def get_average_in_range(
        db: Session, metric_name: str, since: str
    ) -> float | None:
        result = (
            db.query(func.avg(SystemMetric.metric_value))
            .filter(
                SystemMetric.metric_name == metric_name,
                SystemMetric.created_at >= since,
            )
            .scalar()
        )
        return float(result) if result is not None else None
