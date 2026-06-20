from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db,
    get_current_user,
)

from app.models.user import User

from app.schemas.common import SuccessResponse
from app.schemas.creator_brain import (
    BrainProfileResponse,
    BrainInsightsResponse,
    BrainRecommendationsResponse,
    AnalysisHistoryResponse as BrainHistoryResponse,
)

from app.services.creator_brain_service import (
    CreatorBrainService
)

router = APIRouter(
    prefix="/creator-brain",
    tags=["Creator Brain"]
)


@router.get(
    "/profile",
    response_model=SuccessResponse[BrainProfileResponse],
)
def get_brain_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_profile(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": data,
    }


@router.get(
    "/insights",
    response_model=SuccessResponse[BrainInsightsResponse],
)
def get_brain_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_insights(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": {
            "insights": data,
        },
    }


@router.get(
    "/recommendations",
    response_model=SuccessResponse[BrainRecommendationsResponse],
)
def get_brain_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_recommendations(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": {
            "recommendations": data,
        },
    }


@router.get(
    "/history",
    response_model=SuccessResponse[BrainHistoryResponse],
)
def get_analysis_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_analysis_history(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": data,
    }


@router.post(
    "/analyze",
)
def run_creator_analysis(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.run_analysis(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": data,
    }
