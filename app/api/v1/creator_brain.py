from fastapi import APIRouter
from fastapi import Depends

from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_db,
    get_current_user,
)

from app.schemas.user import CurrentUser

from app.schemas.common import SuccessResponse
from app.schemas.creator_brain import (
    BrainProfileResponse,
    BrainInsightsResponse,
    BrainRecommendationsResponse,
    AnalysisHistoryResponse as BrainHistoryResponse,
    AnalysisHistoryListResponse,
)

from app.services.creator_brain_service import (
    CreatorBrainService
)

from app.core.logger import logger
from app.services.creator_score_service import CreatorScoreService

router = APIRouter(
    prefix="/creator-brain",
    tags=["Creator Brain"]
)


@router.get(
    "/profile",
    response_model=SuccessResponse[BrainProfileResponse],
)
def get_brain_profile(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_profile(
        db=db,
        user_id=current_user.id,
    )

    score = CreatorScoreService.get_score(db, current_user.id)
    if not score:
        score = CreatorScoreService.calculate_and_save(db, current_user.id)
        db.commit()

    data["creator_score"] = score

    return {
        "success": True,
        "data": data,
    }


@router.get(
    "/insights",
    response_model=SuccessResponse[BrainInsightsResponse],
)
def get_brain_insights(
    current_user: CurrentUser = Depends(get_current_user),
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
    current_user: CurrentUser = Depends(get_current_user),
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
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = CreatorBrainService.get_analysis_history(
        db=db,
        user_id=current_user.id,
    )

    return {
        "success": True,
        "data": {
            "insight_batches": data.get("insight_batches", []),
            "rec_batches": data.get("rec_batches", []),
            "runs": data.get("runs", []),
        },
    }


@router.post(
    "/analyze",
)
def run_creator_analysis(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    logger.info("Running creator analysis for user_id=%d", current_user.id)
    result = CreatorBrainService.run_analysis(
        db=db,
        user_id=current_user.id,
    )
    db.commit()

    return {
        "success": True,
        "data": result,
    }


@router.get("/decision-scores")
def get_decision_scores(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
    from app.services.decision_engine_service import DecisionEngineService

    scores = CreatorDecisionScoresRepository.get_by_creator_id(db, current_user.id)
    if not scores:
        DecisionEngineService.compute_all_scores(db, current_user.id)
        scores = CreatorDecisionScoresRepository.get_by_creator_id(db, current_user.id)
    db.commit()

    return {
        "success": True,
        "data": {
            "scores": scores.scores if scores else {},
            "computed_at": scores.computed_at if scores else None,
        },
    }


@router.get("/ideas")
def get_ideas(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.ideas_engine_service import IdeasEngineService

    ideas = IdeasEngineService.generate_ideas(db, current_user.id)
    db.commit()

    return {
        "success": True,
        "data": {
            "ideas": ideas,
        },
    }


@router.get("/predictions")
def get_predictions(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.prediction_engine_service import PredictionEngineService

    next_upload = PredictionEngineService.predict_next_upload(db, current_user.id)
    next_month = PredictionEngineService.predict_next_month(db, current_user.id)
    trajectory = PredictionEngineService.predict_growth_trajectory(db, current_user.id)
    db.commit()

    return {
        "success": True,
        "data": {
            "next_upload": next_upload,
            "next_month": next_month,
            "growth_trajectory": trajectory,
        },
    }


@router.get("/intelligence-insights")
def get_intelligence_insights(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.insight_engine_service import InsightEngineService

    insights = InsightEngineService.generate_insights(db, current_user.id)
    db.commit()

    return {
        "success": True,
        "data": {
            "insights": insights,
        },
    }


@router.get("/evidence")
def get_evidence(
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    topic: str | None = None,
    format: str | None = None,
):
    from app.services.evidence_engine_service import EvidenceEngineService

    evidence = None
    if topic:
        evidence = EvidenceEngineService.get_evidence_for_topic(db, current_user.id, topic)
    elif format:
        evidence = EvidenceEngineService.get_evidence_for_format(db, current_user.id, format)
    else:
        evidence = EvidenceEngineService.get_baseline_metrics(db, current_user.id)

    db.commit()

    return {
        "success": True,
        "data": {
            "evidence": evidence,
        },
    }
