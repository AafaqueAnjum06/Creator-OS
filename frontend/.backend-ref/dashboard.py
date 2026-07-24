from pydantic import BaseModel
from datetime import datetime


class VideoItem(BaseModel):
    id: int
    youtube_video_id: str
    title: str
    published_at: datetime
    views: int
    likes: int
    comments: int
    thumbnail_url: str | None = None


class GrowthItem(BaseModel):
    title: str
    view_growth: int
    like_growth: int
    comment_growth: int


class GrowthPeriodData(BaseModel):
    days: int
    views: int
    likes: int
    comments: int
    uploads: int


class GrowthAnalyticsData(BaseModel):
    views_growth: float
    likes_growth: float
    comments_growth: float
    uploads_growth: float
    trend_direction: str
    current_period: GrowthPeriodData
    previous_period: GrowthPeriodData


class TopVideoItem(BaseModel):
    title: str
    views: int
    likes: int
    comments: int
