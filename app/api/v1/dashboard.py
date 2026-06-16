from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db,
    get_current_user
)

from app.models.user import User

from app.services.dashboard_service import (
    DashboardService
)

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/overview")
def get_overview(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    return DashboardService.get_dashboard(
        db=db,
        user_id=current_user.id
    )

@router.get("/videos")
def get_videos(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    return DashboardService.get_videos(
        db=db,
        user_id=current_user.id
    )

@router.get("/growth")
def get_growth(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    return DashboardService.get_growth(
        db=db,
        user_id=current_user.id
    )

@router.get("/top-videos")
def get_top_videos(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    return DashboardService.get_top_videos(
        db=db,
        user_id=current_user.id
    )