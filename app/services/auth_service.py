from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.repositories.user_repository import UserRepository

from app.core.logger import logger


class AuthService:

    @staticmethod
    def get_or_create_user(
        db: Session,
        *,
        google_id: str,
        email: str,
        name: str,
        picture: str | None = None,
    ):

        user = UserRepository.get_by_google_id(
            db,
            google_id
        )

        if user:
            return user

        try:
            user = UserRepository.create(
                db=db,
                google_id=google_id,
                email=email,
                name=name,
                picture=picture,
            )

            db.commit()
            return user
        except IntegrityError:
            db.rollback()
            user = UserRepository.get_by_google_id(db, google_id)
            if user:
                return user
            raise
    
    @staticmethod
    def save_refresh_token(
        db: Session,
        user,
        refresh_token: str
    ):

        result = UserRepository.update_refresh_token(
            db,
            user,
            refresh_token
        )

        db.commit()
        return result
