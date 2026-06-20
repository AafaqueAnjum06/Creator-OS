from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi import Cookie
from app.core.logger import logger

from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.db.session import SessionLocal

from app.core.security import verify_token

from app.repositories.user_repository import UserRepository
from app.repositories.token_blacklist_repository import TokenBlacklistRepository


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="token",
    auto_error=False
)


def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    access_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db)
):

    # Support both Authorization header and httpOnly cookie
    jwt_token = token or access_token

    if not jwt_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )

    try:

        payload = verify_token(jwt_token)

        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )

        jti = payload.get("jti")
        if jti and TokenBlacklistRepository.is_blacklisted(db, jti):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked"
            )

        user = UserRepository.get_by_id(
            db,
            int(user_id)
        )

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )

        return user

    except HTTPException:
        raise

    except Exception as e:

        logger.error("Authentication failed: %s", str(e))

        raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials"
    )
