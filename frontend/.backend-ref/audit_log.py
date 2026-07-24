from pydantic import BaseModel


class AuditLogData(BaseModel):
    id: int
    user_id: int | None
    action: str
    resource_type: str | None
    resource_id: str | None
    metadata_json: str | None
    ip_address: str | None
    created_at: str


class AuditLogListData(BaseModel):
    logs: list[AuditLogData]
    total: int
