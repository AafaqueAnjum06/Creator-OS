from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.common import SuccessResponse
from app.schemas.audit_log import AuditLogListData
from app.services.audit_log_service import AuditLogService

router = APIRouter(
    prefix="/audit-logs",
    tags=["Audit Logs"],
)


@router.get("", response_model=SuccessResponse[AuditLogListData])
def get_audit_logs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50,
    offset: int = 0,
):
    logs = AuditLogService.get_user_logs(db, current_user.id, limit, offset)
    from app.repositories.audit_log_repository import AuditLogRepository
    total = AuditLogRepository.count(db)

    return {
        "success": True,
        "data": {
            "logs": [
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "metadata_json": log.metadata_json,
                    "ip_address": log.ip_address,
                    "created_at": str(log.created_at),
                }
                for log in logs
            ],
            "total": total,
        },
    }
