from typing import Optional

from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db,
    get_current_user
)

from app.schemas.user import CurrentUser

from app.schemas.common import SuccessResponse, PaginatedData
from app.schemas.dashboard import VideoItem, GrowthItem, GrowthAnalyticsData, TopVideoItem
from app.schemas.analytics import AnalyticsTimeSeriesData

from app.services.dashboard_service import (
    DashboardService
)
from app.services.growth_service import (
    GrowthService
)
from app.services.growth_intelligence_service import (
    GrowthIntelligenceService,
)
from app.services.analytics_time_service import (
    AnalyticsTimeService
)
from app.services.executive_intelligence_service import (
    ExecutiveIntelligenceService
)
from app.services.prediction_visualization_service import (
    PredictionVisualizationService
)
router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/overview")
def get_overview(
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_dashboard(
        db=db,
        user_id=current_user.id,
        channel_id=channel_id,
    )

    return {
        "success": True,
        "data": data
    }

@router.get("/executive-overview")
def get_executive_overview(
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):
    data = ExecutiveIntelligenceService.get_executive_overview(
        db=db,
        creator_id=current_user.id,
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
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_videos(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        channel_id=channel_id,
    )

    return {
        "success": True,
        "data": data
    }

@router.get("/growth", response_model=SuccessResponse[PaginatedData[GrowthItem]])
def get_growth(
    page: int = 1,
    page_size: int = 20,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_growth(
        db=db,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        channel_id=channel_id,
    )

    return {
        "success": True,
        "data": data
    }

@router.get(
    "/growth/analytics",
    response_model=SuccessResponse[GrowthAnalyticsData],
)
def get_growth_analytics(
    days: int = 30,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):
    if days < 1 or days > 365:
        days = 30
    data = GrowthIntelligenceService.analyze_growth(
        db=db,
        user_id=current_user.id,
        days=days,
        channel_id=channel_id,
    )
    return {
        "success": True,
        "data": data,
    }


@router.get("/top-videos", response_model=SuccessResponse[list[TopVideoItem]])
def get_top_videos(
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(
        get_current_user
    ),
    db: Session = Depends(get_db)
):

    data = DashboardService.get_top_videos(
        db=db,
        user_id=current_user.id,
        channel_id=channel_id,
    )

    return {
        "success": True,
        "data": data
    }


@router.get("/forecast")
def get_forecast(
    days: int = 90,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = PredictionVisualizationService.get_combined_forecast(
        db=db,
        creator_id=current_user.id,
        days=days,
    )
    return {"success": True, "data": data}


@router.get("/forecast/velocity")
def get_forecast_velocity(
    days: int = 30,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = PredictionVisualizationService.get_growth_velocity(
        db=db,
        creator_id=current_user.id,
        days=days,
    )
    return {"success": True, "data": data}


@router.get("/forecast/scenarios")
def get_scenarios(
    scenario_type: str = "increase_frequency",
    params: str = "{}",
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    import json
    try:
        custom_params = json.loads(params)
    except (json.JSONDecodeError, TypeError):
        custom_params = {}

    defaults = {}
    if scenario_type == "increase_frequency":
        defaults["current_vpw"] = 1.0
        defaults["target_vpw"] = 2.0
    elif scenario_type == "improve_ctr":
        defaults["improvement_pct"] = 10
        defaults["uploads_per_month"] = 4
    elif scenario_type == "improve_retention":
        defaults["improvement_pct"] = 15
        defaults["uploads_per_month"] = 4
    elif scenario_type == "add_shorts":
        defaults["existing_shorts"] = 0
        defaults["shorts_per_week"] = 3

    defaults.update(custom_params)

    data = PredictionVisualizationService.simulate_scenario(
        db=db,
        creator_id=current_user.id,
        scenario_type=scenario_type,
        params=defaults,
    )
    return {"success": True, "data": data}


@router.get("/forecast/timeline")
def get_intelligence_timeline(
    days: int = 90,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = PredictionVisualizationService.get_intelligence_timeline(
        db=db,
        creator_id=current_user.id,
        days=days,
    )
    return {"success": True, "data": data}


@router.get("/forecast/decision-scores")
def get_decision_score_history(
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = PredictionVisualizationService.get_decision_score_history(
        db=db,
        creator_id=current_user.id,
    )
    return {"success": True, "data": data}


@router.get("/forecast/topic-trends")
def get_topic_performance_trends(
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = PredictionVisualizationService.get_topic_performance_trends(
        db=db,
        creator_id=current_user.id,
    )
    return {"success": True, "data": data}


@router.get(
    "/analytics/daily",
    response_model=SuccessResponse[AnalyticsTimeSeriesData],
)
def get_daily_analytics(
    days: int = 30,
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if days < 1 or days > 365:
        days = 30

    data = AnalyticsTimeService.get_daily_series(
        db=db,
        user_id=current_user.id,
        days=days,
        channel_id=channel_id,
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
    channel_id: Optional[int] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if weeks < 1 or weeks > 104:
        weeks = 12

    data = AnalyticsTimeService.get_weekly_series(
        db=db,
        user_id=current_user.id,
        weeks=weeks,
        channel_id=channel_id,
    )

    return {
        "success": True,
        "data": data,
    }


