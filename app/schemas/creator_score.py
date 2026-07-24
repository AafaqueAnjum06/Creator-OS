from datetime import datetime

from pydantic import BaseModel


class CreatorScoreData(BaseModel):
    score: float
    consistency_score: float
    growth_score: float
    engagement_score: float
    performance_score: float = 0.0
    content_intelligence_score: float = 0.0
    category: str
    created_at: datetime | None = None
    improvement_suggestions: list[str] = []


class CreatorScoreWithBreakdown(CreatorScoreData):
    pass
