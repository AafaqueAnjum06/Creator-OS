import json
from app.db.session import SessionLocal

from app.repositories.user_repository import (
    UserRepository
)

from app.services.full_sync_service import (
    FullSyncService
)

from app.core.logger import logger


def run_sync_all():
    """Execute a full sync for every registered user."""
    db = SessionLocal()

    try:
        users = UserRepository.get_all(db)
        successful = 0
        failed = 0

        for user in users:
            try:
                result = FullSyncService.sync_user(
                    db,
                    user.id
                )
                logger.info("Successfully synced user %s: %s", user.email, result)
                successful += 1
            except Exception as e:
                logger.error("Failed to sync user %s. Error: %s", user.email, str(e))
                failed += 1

        summary = {
            "successful": successful,
            "failed": failed
        }
        print(json.dumps(summary, indent=2))
        logger.info("Batch sync completed: %s", summary)

    finally:
        db.close()


if __name__ == "__main__":
    run_sync_all()