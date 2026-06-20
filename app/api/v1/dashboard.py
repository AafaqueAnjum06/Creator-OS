from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db,
    get_current_user
)

from app.models.user import User

from app.schemas.common import SuccessResponse, PaginatedData
from app.schemas.dashboard import VideoItem, GrowthItem, TopVideoItem
from app.schemas.analytics import AnalyticsTimeSeriesData

from app.services.dashboard_service import (
    DashboardService
)
from app.services.analytics_time_service import (
    AnalyticsTimeService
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

    data = DashboardService.get_dashboard(
        db=db,
        user_id=current_user.id
    )

    return {
        "success": True,
        "data": data
    }

@router.get("/videos", response_model=SuccessResponse[PaginatedData[VideoItem]])
def get_videos(
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_videos(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search
    )

    return {
        "success": True,
        "data": data
    }

@router.get("/growth", response_model=SuccessResponse[PaginatedData[GrowthItem]])
def get_growth(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_growth(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size
    )

    return {
        "success": True,
        "data": data
    }

@router.get("/top-videos", response_model=SuccessResponse[list[TopVideoItem]])
def get_top_videos(
    current_user: User = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_top_videos(
        db=db,
        user_id=current_user.id
    )

    return {
        "success": True,
        "data": data
    }


@router.get(
    "/analytics/daily",
    response_model=SuccessResponse[AnalyticsTimeSeriesData],
)
def get_daily_analytics(
    days: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if days < 1 or days > 365:
        days = 30

    data = AnalyticsTimeService.get_daily_series(
        db=db,
        user_id=current_user.id,
        days=days,
    )

    return {
        "success": True,
        "data": data,
    }


@router.get(
    "/analytics/weekly",
    response_model=SuccessResponse[AnalyticsTimeSeriesData],
)
def get_weekly_analytics(
    weeks: int = 12,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if weeks < 1 or weeks > 104:
        weeks = 12

    data = AnalyticsTimeService.get_weekly_series(
        db=db,
        user_id=current_user.id,
        weeks=weeks,
    )

    return {
        "success": True,
        "data": data,
    }