from datetime import datetime

from pydantic import BaseModel, Field


class CreatorMemoryResponse(BaseModel):
    id: int
    user_id: int
    memory_type: str
    title: str
    content: str
    importance_score: float
    source: str | None = None
    created_at: datetime
    updated_at: datetime


class CreatorMemoryListResponse(BaseModel):
    memories: list[CreatorMemoryResponse] = []


class CreatorMemoryCreate(BaseModel):
    memory_type: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=10000)
    importance_score: float = 0.5
    source: str | None = Field(None, max_length=100)


class CreatorProfileResponse(BaseModel):
    id: int | None = None
    user_id: int | None = None
    summary: str | None = None
    strengths: str | None = None
    weaknesses: str | None = None
    opportunities: str | None = None
    risks: str | None = None
    generated_at: datetime | None = None
