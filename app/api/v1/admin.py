from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user, require_admin
from app.schemas.user import CurrentUser
from app.services.consistency_service import ConsistencyService

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


@router.get("/data-health")
def get_data_health(
    current_user: CurrentUser = Depends(require_admin),
    db: Session = Depends(get_db)
):
    health = ConsistencyService.get_data_health(
        db, user_id=None
    )
    return {
        "success": True,
        "data": health
    }
