from sqlalchemy.orm import Session

from app.models import user
from app.models.user import User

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
            google_refresh_token=refresh_token
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user
    
    @staticmethod
    def update_refresh_token(
        db: Session,
        user: User,
        refresh_token: str
    ):

        user.google_refresh_token = refresh_token

        db.commit()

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

        return user.google_refresh_token
    
    @staticmethod
    def get_all(
        db: Session
    ):
        return db.query(User).all()