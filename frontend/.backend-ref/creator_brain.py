from datetime import datetime

from pydantic import BaseModel


class CreatorFeaturesData(BaseModel):
    niche: str | None = None
    avg_views: int = 0
    median_views: int = 0
    avg_ctr: float = 0.0
    avg_retention: float = 0.0
    avg_video_duration: int = 0
    best_topics: list[str] = []
    worst_topics: list[str] = []
    best_upload_days: list[str] = []
    best_upload_time: str | None = None
    content_style: str | None = None
    growth_pattern: str | None = None
    audience_behavior: dict = {}
    updated_at: datetime | None = None


class CreatorProfileData(BaseModel):
    niche: str | None = None
    creator_type: str | None = None
    best_content: list[str] = []
    worst_content: list[str] = []
    best_duration: str = "N/A"
    best_upload_day: str | None = None
    growth_pattern: str | None = None
    audience_behavior: dict = {}
    avg_views: int = 0
    median_views: int = 0
    avg_ctr: float = 0.0


class AIInsightData(BaseModel):
    id: int
    type: str
    title: str
    description: str
    priority: str
    confidence: float = 0.0
    source: str = "deterministic"
    metadata_json: dict = {}
    created_at: datetime


class RecommendationData(BaseModel):
    id: int
    recommendation_type: str
    content: str
    confidence: float
    created_at: datetime


class BrainProfileResponse(BaseModel):
    profile: CreatorProfileData | None = None
    features: CreatorFeaturesData | None = None


class BrainInsightsResponse(BaseModel):
    insights: list[AIInsightData] = []


class BrainRecommendationsResponse(BaseModel):
    recommendations: list[RecommendationData] = []


class BatchInfo(BaseModel):
    batch_timestamp: datetime
    count: int


class AnalysisHistoryResponse(BaseModel):
    insight_batches: list[BatchInfo] = []
    rec_batches: list[BatchInfo] = []


class AnalysisRunItem(BaseModel):
    id: int
    provider: str
    model: str
    analysis_type: str
    videos_analyzed: int
    insights_count: int
    recommendations_count: int
    summary: str | None = None
    created_at: datetime


class AnalysisHistoryListResponse(BaseModel):
    runs: list[AnalysisRunItem] = []
