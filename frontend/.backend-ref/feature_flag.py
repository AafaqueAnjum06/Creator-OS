from pydantic import BaseModel


class FeatureFlagData(BaseModel):
    id: int
    name: str
    description: str | None
    enabled: bool
    created_at: str | None = None


class FeatureFlagListData(BaseModel):
    flags: list[FeatureFlagData]


class FeatureFlagToggleData(BaseModel):
    enabled: bool
