from sqlalchemy.orm import Session

from app.repositories.feature_flag_repository import FeatureFlagRepository
from app.core.logger import logger


FLAG_NAMES = {
    "creator_brain_v2": "Creator Brain V2 - Enhanced AI analysis",
    "video_intelligence": "Video Intelligence - Advanced video analysis",
    "prediction_engine": "Prediction Engine - View/engagement forecasting",
    "competitor_intelligence": "Competitor Intelligence - Competitor channel analysis",
    "copilot_chat": "Copilot Chat - AI chat assistant",
}


class FeatureFlagService:
    @staticmethod
    def ensure_default_flags(db: Session) -> None:
        for name, description in FLAG_NAMES.items():
            existing = FeatureFlagRepository.get_by_name(db, name)
            if not existing:
                FeatureFlagRepository.create(db, name=name, description=description)
                logger.info("Created feature flag: %s", name)
        db.flush()

    @staticmethod
    def is_enabled(db: Session, flag_name: str, user_id: int | None = None) -> bool:
        if user_id is not None:
            return FeatureFlagRepository.is_enabled_for_user(db, flag_name, user_id)
        flag = FeatureFlagRepository.get_by_name(db, flag_name)
        return flag.enabled if flag else False

    @staticmethod
    def get_all_flags(db: Session) -> list[dict]:
        flags = FeatureFlagRepository.get_all(db)
        return [
            {
                "id": f.id,
                "name": f.name,
                "description": f.description,
                "enabled": f.enabled,
                "created_at": f.created_at,
            }
            for f in flags
        ]

    @staticmethod
    def set_flag(db: Session, flag_id: int, enabled: bool) -> dict | None:
        flag = FeatureFlagRepository.get_by_id(db, flag_id)
        if not flag:
            return None
        FeatureFlagRepository.set_enabled(db, flag, enabled)
        db.flush()
        return {
            "id": flag.id,
            "name": flag.name,
            "description": flag.description,
            "enabled": flag.enabled,
        }

    @staticmethod
    def assign_to_user(db: Session, flag_id: int, user_id: int) -> bool:
        flag = FeatureFlagRepository.get_by_id(db, flag_id)
        if not flag:
            return False
        FeatureFlagRepository.assign_to_user(db, flag, user_id)
        db.flush()
        return True

    @staticmethod
    def remove_from_user(db: Session, flag_id: int, user_id: int) -> bool:
        flag = FeatureFlagRepository.get_by_id(db, flag_id)
        if not flag:
            return False
        FeatureFlagRepository.remove_from_user(db, flag, user_id)
        db.flush()
        return True

    @staticmethod
    def get_user_flags(db: Session, user_id: int) -> list[dict]:
        flags = FeatureFlagRepository.get_user_flags(db, user_id)
        return [
            {
                "id": f.id,
                "name": f.name,
                "description": f.description,
                "enabled": f.enabled,
            }
            for f in flags
        ]
