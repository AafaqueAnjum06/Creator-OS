import json
from sqlalchemy.orm import Session

from app.repositories.audit_log_repository import AuditLogRepository
from app.core.logger import logger


class AuditLogService:
    ACTIONS = {
        "USER_LOGIN": "user_login",
        "USER_LOGOUT": "user_logout",
        "YOUTUBE_CONNECT": "youtube_connect",
        "YOUTUBE_SYNC_VIDEOS": "youtube_sync_videos",
        "YOUTUBE_SYNC_ANALYTICS": "youtube_sync_analytics",
        "YOUTUBE_SYNC_FULL": "youtube_sync_full",
        "SYNC_STARTED": "sync_started",
        "SYNC_COMPLETED": "sync_completed",
        "CREATOR_ANALYSIS_GENERATED": "creator_analysis_generated",
        "RECOMMENDATION_GENERATED": "recommendation_generated",
        "SETTINGS_UPDATED": "settings_updated",
        "CREATOR_SCORE_CALCULATED": "creator_score_calculated",
    }

    @staticmethod
    def log(
        db: Session,
        action: str,
        user_id: int | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        metadata: dict | None = None,
        ip_address: str | None = None,
    ) -> None:
        try:
            AuditLogRepository.create(
                db=db,
                user_id=user_id,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                metadata_json=json.dumps(metadata) if metadata else None,
                ip_address=ip_address,
            )
            db.flush()
        except Exception as e:
            logger.error("Failed to write audit log: %s", str(e))

    @staticmethod
    def get_user_logs(
        db: Session, user_id: int, limit: int = 50, offset: int = 0
    ) -> list:
        return AuditLogRepository.get_by_user_id(db, user_id, limit, offset)

    @staticmethod
    def get_all_logs(db: Session, limit: int = 100, offset: int = 0) -> list:
        return AuditLogRepository.get_all(db, limit, offset)
