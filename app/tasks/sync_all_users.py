from app.db.session import SessionLocal

from app.repositories.user_repository import (
    UserRepository
)

from app.services.full_sync_service import (
    FullSyncService
)

db = SessionLocal()

users = UserRepository.get_all(db)

for user in users:

    result = FullSyncService.sync_user(
        db,
        user.id
    )

    print(result)

db.close()