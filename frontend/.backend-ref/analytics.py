from pydantic import BaseModel


class TimeSeriesPoint(BaseModel):
    date: str
    views: int
    likes: int
    comments: int


class AnalyticsTimeSeriesData(BaseModel):
    points: list[TimeSeriesPoint]
    has_data: bool
