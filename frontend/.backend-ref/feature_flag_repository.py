from sqlalchemy.orm import Session

from app.models.feature_flag import FeatureFlag, UserFeatureFlag


class FeatureFlagRepository:
    @staticmethod
    def get_all(db: Session) -> list[FeatureFlag]:
        return db.query(FeatureFlag).all()

    @staticmethod
    def get_by_name(db: Session, name: str) -> FeatureFlag | None:
        return db.query(FeatureFlag).filter(FeatureFlag.name == name).first()

    @staticmethod
    def get_by_id(db: Session, flag_id: int) -> FeatureFlag | None:
        return db.query(FeatureFlag).filter(FeatureFlag.id == flag_id).first()

    @staticmethod
    def create(db: Session, name: str, description: str | None = None) -> FeatureFlag:
        flag = FeatureFlag(name=name, description=description)
        db.add(flag)
        db.flush()
        return flag

    @staticmethod
    def set_enabled(db: Session, flag: FeatureFlag, enabled: bool) -> FeatureFlag:
        flag.enabled = enabled
        db.flush()
        return flag

    @staticmethod
    def is_enabled_for_user(db: Session, flag_name: str, user_id: int) -> bool:
        flag = db.query(FeatureFlag).filter(FeatureFlag.name == flag_name).first()
        if not flag:
            return False
        if flag.enabled:
            return True
        uff = (
            db.query(UserFeatureFlag)
            .filter(
                UserFeatureFlag.feature_flag_id == flag.id,
                UserFeatureFlag.user_id == user_id,
            )
            .first()
        )
        return uff is not None

    @staticmethod
    def get_user_flags(db: Session, user_id: int) -> list[FeatureFlag]:
        user_flag_ids = (
            db.query(UserFeatureFlag.feature_flag_id)
            .filter(UserFeatureFlag.user_id == user_id)
            .subquery()
        )
        return (
            db.query(FeatureFlag)
            .filter(
                FeatureFlag.id.in_(user_flag_ids) | (FeatureFlag.enabled == True)
            )
            .all()
        )

    @staticmethod
    def assign_to_user(db: Session, flag: FeatureFlag, user_id: int) -> UserFeatureFlag:
        existing = (
            db.query(UserFeatureFlag)
            .filter(
                UserFeatureFlag.feature_flag_id == flag.id,
                UserFeatureFlag.user_id == user_id,
            )
            .first()
        )
        if existing:
            return existing
        uff = UserFeatureFlag(user_id=user_id, feature_flag_id=flag.id)
        db.add(uff)
        db.flush()
        return uff

    @staticmethod
    def remove_from_user(db: Session, flag: FeatureFlag, user_id: int) -> None:
        db.query(UserFeatureFlag).filter(
            UserFeatureFlag.feature_flag_id == flag.id,
            UserFeatureFlag.user_id == user_id,
        ).delete()
        db.flush()
