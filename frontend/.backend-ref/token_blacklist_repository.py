from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.token_blacklist import TokenBlacklist


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TokenBlacklistRepository:

    @staticmethod
    def add(
        db: Session,
        jti: str,
        expires_at: datetime
    ) -> TokenBlacklist:
        entry = TokenBlacklist(
            jti=jti,
            expires_at=expires_at.replace(tzinfo=None)
        )
        db.add(entry)
        db.flush()
        return entry

    @staticmethod
    def is_blacklisted(
        db: Session,
        jti: str
    ) -> bool:
        now = _utcnow()
        return (
            db.query(TokenBlacklist.id)
            .filter(
                TokenBlacklist.jti == jti,
                TokenBlacklist.expires_at > now
            )
            .first() is not None
        )

    @staticmethod
    def clean_expired(
        db: Session
    ):
        now = _utcnow()
        deleted = (
            db.query(TokenBlacklist)
            .filter(
                TokenBlacklist.expires_at <= now
            )
            .delete()
        )
        db.commit()
        return deleted
