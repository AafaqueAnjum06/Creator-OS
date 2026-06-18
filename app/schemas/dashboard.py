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


class TopVideoItem(BaseModel):
    title: str
    views: int
    likes: int
    comments: int
