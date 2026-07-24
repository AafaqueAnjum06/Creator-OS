from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.user import User
from app.utils.encryption import encrypt_token, decrypt_token


class UserRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        user_id: int
    ) -> User | None:
        return (
            db.query(User)
            .filter(User.id == user_id)
            .first()
        )

    @staticmethod
    def get_by_email(
        db: Session,
        email: str
    ) -> User | None:
        return (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

    @staticmethod
    def get_by_google_id(
        db: Session,
        google_id: str
    ) -> User | None:
        return (
            db.query(User)
            .filter(User.google_id == google_id)
            .first()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        google_id: str,
        email: str,
        name: str,
        picture: str | None = None,
        refresh_token: str | None = None
    ) -> User:

        user = User(
            google_id=google_id,
            email=email,
            name=name,
            picture=picture,
            google_refresh_token=encrypt_token(refresh_token) if refresh_token else None,
        )

        db.add(user)
        db.flush()
        db.refresh(user)

        return user
    
    @staticmethod
    def update_refresh_token(
        db: Session,
        user: User,
        refresh_token: str
    ):

        user.google_refresh_token = encrypt_token(refresh_token)

        db.flush()
        db.refresh(user)

        return user
    
    @staticmethod
    def get_refresh_token(
        db: Session,
        user_id: int
    ) -> str | None:

        user = (
            db.query(User)
            .filter(User.id == user_id)
            .first()
        )

        if not user:
            return None

        raw = user.google_refresh_token
        if not raw:
            return None

        try:
            return decrypt_token(raw)
        except Exception:
            logger.warning(
                "Failed to decrypt Google refresh token for user_id=%s",
                user_id,
            )
            return None
    
    @staticmethod
    def clear_refresh_token(
        db: Session,
        user_id: int
    ) -> None:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.google_refresh_token = None
            db.flush()

    @staticmethod
    def get_all(
        db: Session
    ):
        return db.query(User).all()
