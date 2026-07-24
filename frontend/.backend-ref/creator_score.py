from pydantic import BaseModel


class CreatorScoreData(BaseModel):
    score: float
    consistency_score: float
    topic_score: float
    growth_score: float
    engagement_score: float
    category: str
    created_at: str | None = None
    improvement_suggestions: list[str] = []


class CreatorScoreWithBreakdown(CreatorScoreData):
    pass
