from fastapi import Depends
from fastapi import HTTPException
from fastapi import status
from fastapi import Cookie
from app.core.logger import logger

from fastapi.security import OAuth2PasswordBearer

from sqlalchemy.orm import Session

from app.db.session import SessionLocal

from app.core.security import verify_token
from app.core.config import settings

from app.repositories.user_repository import UserRepository
from app.repositories.token_blacklist_repository import TokenBlacklistRepository
from app.schemas.user import CurrentUser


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

        return CurrentUser.model_validate(user)

    except HTTPException:
        raise

    except Exception as e:

        logger.error("Authentication failed: %s", str(e))

        raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials"
    )


def verify_channel_access(channel_id: int, current_user: CurrentUser, db: Session) -> bool:
    from app.repositories.channel_repository import ChannelRepository

    if not channel_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Channel ID is required",
        )

    channel = ChannelRepository.get_by_id(db, channel_id)
    if not channel:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Channel not found",
        )

    if channel.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: channel does not belong to user",
        )

    return True


def require_admin(current_user: CurrentUser = Depends(get_current_user)):
    if not settings.ADMIN_USER_IDS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access not configured",
        )
    admin_ids = [int(x.strip()) for x in settings.ADMIN_USER_IDS.split(",") if x.strip()]
    if current_user.id not in admin_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user
