from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository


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

        return UserRepository.create(
            db=db,
            google_id=google_id,
            email=email,
            name=name,
            picture=picture,
        )
    
    @staticmethod
    def save_refresh_token(
        db: Session,
        user,
        refresh_token: str
    ):

        return UserRepository.update_refresh_token(
            db,
            user,
            refresh_token
        )