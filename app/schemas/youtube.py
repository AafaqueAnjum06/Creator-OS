from pydantic import BaseModel


class ConnectChannelData(BaseModel):
    id: int
    title: str
    youtube_channel_id: str


class SyncVideosData(BaseModel):
    videos_created: int


class SyncAnalyticsData(BaseModel):
    videos_synced: int
