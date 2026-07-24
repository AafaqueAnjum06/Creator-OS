from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.backup_log import BackupLog


class BackupLogRepository:
    @staticmethod
    def create(db: Session, file_name: str, file_size: int, status: str) -> BackupLog:
        entry = BackupLog(
            file_name=file_name,
            file_size=file_size,
            status=status,
        )
        db.add(entry)
        db.flush()
        return entry

    @staticmethod
    def get_recent(db: Session, limit: int = 30) -> list[BackupLog]:
        return (
            db.query(BackupLog)
            .order_by(desc(BackupLog.created_at))
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_latest_successful(db: Session) -> BackupLog | None:
        return (
            db.query(BackupLog)
            .filter(BackupLog.status == "completed")
            .order_by(desc(BackupLog.created_at))
            .first()
        )
