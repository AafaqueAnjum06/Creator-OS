from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)

from app.models.base import Base


class PipelineExecution(Base):
    __tablename__ = "pipeline_execution"

    id = Column(Integer, primary_key=True, index=True)
    execution_uuid = Column(String, unique=True, nullable=False)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    pipeline_version = Column(String, nullable=False)
    status = Column(String, default="running")
    total_stages = Column(Integer, default=0)
    completed_stages = Column(JSON, default=list)
    failed_stages = Column(JSON, default=list)
    overall_success = Column(Boolean, nullable=True)
    duration_seconds = Column(Float, nullable=True)
    triggered_by = Column(String, default="manual")
    is_rollback = Column(Boolean, default=False)
    parent_execution_id = Column(Integer, nullable=True)
    stage_results = Column(JSON, nullable=True)
    error_summary = Column(Text, nullable=True)
    algorithm_versions = Column(JSON, nullable=True)
    feature_versions = Column(JSON, nullable=True)
    dna_version = Column(String, nullable=True)
    prediction_version = Column(String, nullable=True)
    evidence_version = Column(String, nullable=True)
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    completed_at = Column(DateTime, nullable=True)
