from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException

from pydantic import BaseModel

from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.schemas.user import CurrentUser
from app.schemas.common import SuccessResponse
from app.services.recommendation_feedback_service import (
    RecommendationFeedbackService,
)

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


from pydantic import Field


class FeedbackInput(BaseModel):
    feedback_type: str = Field(..., min_length=1, max_length=50, pattern=r'^[a-zA-Z_\-]+$')
    related_video_id: str | None = None
    result_metrics: dict | None = None


class FeedbackData(BaseModel):
    id: int
    recommendation_id: int
    feedback_type: str
    related_video_id: str | None = None
    created_at: str | None = None


@router.post(
    "/{recommendation_id}/feedback",
    response_model=SuccessResponse[FeedbackData],
)
def submit_feedback(
    recommendation_id: int,
    body: FeedbackInput,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        result = RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=recommendation_id,
            user_id=current_user.id,
            feedback_type=body.feedback_type,
            related_video_id=body.related_video_id,
            result_metrics=body.result_metrics,
        )
        db.commit()
        return {"success": True, "data": result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/{recommendation_id}/feedback",
    response_model=SuccessResponse[list[FeedbackData]],
)
def get_recommendation_feedback(
    recommendation_id: int,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = RecommendationFeedbackService.get_feedback_for_recommendation(
        db=db,
        recommendation_id=recommendation_id,
        user_id=current_user.id,
    )
    return {"success": True, "data": result}


class UserFeedbackMapData(BaseModel):
    feedback_map: dict[str, str]


@router.get(
    "/feedback",
    response_model=SuccessResponse[UserFeedbackMapData],
)
def get_user_feedback_map(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    feedback_map = RecommendationFeedbackService.get_user_feedback_map(
        db=db,
        user_id=current_user.id,
    )
    return {
        "success": True,
        "data": {
            "feedback_map": {str(k): v for k, v in feedback_map.items()},
        },
    }
