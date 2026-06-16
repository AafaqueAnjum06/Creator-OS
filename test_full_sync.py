from app.db.session import SessionLocal
from app.services.full_sync_service import (
    FullSyncService
)

db = SessionLocal()

result = FullSyncService.sync_user(
    db=db,
    user_id=1
)

print(result)

db.close()