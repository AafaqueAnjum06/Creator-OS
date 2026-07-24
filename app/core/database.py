import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


def _get_pool_config():
    """Return appropriate pool config based on environment."""
    is_testing = os.getenv("TESTING", "").lower() in ("1", "true", "yes")
    if is_testing or settings.DATABASE_URL.startswith("sqlite"):
        return {
            "pool_pre_ping": True,
        }

    return {
        "pool_size": int(os.getenv("DB_POOL_SIZE", "10")),
        "max_overflow": int(os.getenv("DB_POOL_OVERFLOW", "20")),
        "pool_pre_ping": True,
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", "3600")),
        "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT", "30")),
        "connect_args": {
            "connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "10")),
        },
    }


engine = create_engine(
    settings.DATABASE_URL,
    **_get_pool_config(),
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)
