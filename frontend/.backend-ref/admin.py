from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.services.consistency_service import ConsistencyService

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


@router.get("/data-health")
def get_data_health(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    health = ConsistencyService.get_data_health(
        db, user_id=current_user.id
    )
    return {
        "success": True,
        "data": health
    }
