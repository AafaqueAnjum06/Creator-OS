from pydantic import BaseModel


class MetricPointData(BaseModel):
    metric_name: str
    metric_value: float
    created_at: str


class MetricsDashboardData(BaseModel):
    metrics: dict[str, float]
    total_metrics: int
