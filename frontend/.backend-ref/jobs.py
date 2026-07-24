from datetime import datetime

from pydantic import BaseModel


class JobStatusData(BaseModel):
    id: int
    job_type: str
    status: str
    progress: float
    error: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class SyncStartResponse(BaseModel):
    job_id: int
    status: str
    message: str
