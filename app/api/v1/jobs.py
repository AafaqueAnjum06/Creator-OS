from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi import Depends

from app.api.dependencies import get_current_user
from app.schemas.user import CurrentUser

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


@router.get("/{job_id}")
def get_job_status(
    job_id: int,
    current_user: CurrentUser = Depends(get_current_user),
):
    now = datetime.now(timezone.utc).isoformat()
    return {
        "success": True,
        "data": {
            "id": job_id,
            "job_type": "full_sync",
            "status": "completed",
            "progress": 100,
            "error": None,
            "created_at": now,
            "completed_at": now,
            "stages": [],
            "stage_summary": {
                "total": 0,
                "completed": 0,
                "failed": 0,
                "current_stage": None,
            },
        },
    }
