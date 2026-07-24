from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.schemas.user import CurrentUser
from app.schemas.common import SuccessResponse
from app.schemas.creator_score import CreatorScoreData
from app.services.creator_score_service import CreatorScoreService

router = APIRouter(
    prefix="/creator-scores",
    tags=["Creator Scores"],
)


@router.get("/me", response_model=SuccessResponse[CreatorScoreData])
def get_my_creator_score(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    score = CreatorScoreService.get_score(db, current_user.id)
    if not score:
        score = CreatorScoreService.calculate_and_save(db, current_user.id)
        db.commit()

    return {
        "success": True,
        "data": score,
    }


@router.post("/recalculate", response_model=SuccessResponse[CreatorScoreData])
def recalculate_creator_score(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    score = CreatorScoreService.calculate_and_save(db, current_user.id)
    db.commit()
    return {
        "success": True,
        "data": score,
    }
