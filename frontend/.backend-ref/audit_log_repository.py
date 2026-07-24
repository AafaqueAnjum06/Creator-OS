from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.audit_log import AuditLog


class AuditLogRepository:
    @staticmethod
    def create(db: Session, **kwargs) -> AuditLog:
        entry = AuditLog(**kwargs)
        db.add(entry)
        db.flush()
        return entry

    @staticmethod
    def get_by_user_id(
        db: Session, user_id: int, limit: int = 50, offset: int = 0
    ) -> list[AuditLog]:
        return (
            db.query(AuditLog)
            .filter(AuditLog.user_id == user_id)
            .order_by(desc(AuditLog.created_at))
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_action(
        db: Session, action: str, limit: int = 50
    ) -> list[AuditLog]:
        return (
            db.query(AuditLog)
            .filter(AuditLog.action == action)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_all(db: Session, limit: int = 100, offset: int = 0) -> list[AuditLog]:
        return (
            db.query(AuditLog)
            .order_by(desc(AuditLog.created_at))
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def count(db: Session) -> int:
        return db.query(AuditLog).count()
