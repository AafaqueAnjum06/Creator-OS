from pydantic import BaseModel
from typing import Any


class UserData(BaseModel):
    id: int
    email: str
    name: str
    picture: str | None = None


class ChannelData(BaseModel):
    id: int
    title: str
    subscribers: int
    videos: int
    views: int


class TotalsData(BaseModel):
    views: int
    likes: int
    comments: int


class TopVideoData(BaseModel):
    title: str
    views: int


class OverviewData(BaseModel):
    channel: ChannelData
    totals: TotalsData
    top_video: TopVideoData | None = None


class OverviewNoChannelData(BaseModel):
    message: str = "No channel connected"
