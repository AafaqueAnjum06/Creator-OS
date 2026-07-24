from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db, verify_channel_access
from app.services.intelligence_v2.autonomous_strategist_service import (
    AutonomousStrategistService,
)
from app.services.intelligence_v2.competitive_intelligence_service import (
    CompetitiveIntelligenceService,
)
from app.services.intelligence_v2.executive_intelligence_v2_service import (
    ExecutiveIntelligenceV2Service,
)
from app.services.intelligence_v2.pipeline_orchestrator_v2_service import (
    PipelineOrchestratorV2Service,
)
from app.services.intelligence_v2.validation_framework_service import (
    ValidationFrameworkService,
)

router = APIRouter(prefix="/api/v1/intelligence-v2", tags=["intelligence-v2"])


@router.get("/executive/{channel_id}")
def get_executive_intelligence(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    result = ExecutiveIntelligenceV2Service.get_executive_intelligence(db, current_user.id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.post("/pipeline/run/{channel_id}")
def run_pipeline(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    result = PipelineOrchestratorV2Service.run_full_pipeline(db, current_user.id)
    db.commit()
    return result


@router.get("/validate/{channel_id}")
def validate_intelligence(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    return ValidationFrameworkService.validate_all(db, current_user.id)


@router.get("/opportunities/{channel_id}")
def get_opportunities(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    return AutonomousStrategistService.detect_opportunities(db, current_user.id)


@router.get("/risks/{channel_id}")
def get_risks(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    return AutonomousStrategistService.detect_risks(db, current_user.id)


@router.get("/briefing/{channel_id}")
def get_briefing(
    channel_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    return AutonomousStrategistService.generate_executive_briefing(db, current_user.id)


@router.get("/profile/{channel_id}")
def get_creator_profile(
    channel_id: int,
    competitor_id: int | None = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    verify_channel_access(channel_id, current_user, db)
    if competitor_id:
        return CompetitiveIntelligenceService.compute_competitive_position(db, current_user.id, [competitor_id])
    return {"message": "Register creator profiles first"}
