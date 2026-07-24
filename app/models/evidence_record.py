from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)

from app.models.base import Base


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    recommendation_id = Column(
        Integer,
        ForeignKey("creator_recommendations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    evidence_type = Column(String(64), nullable=False, index=True)
    evidence_version = Column(String(32), nullable=False)

    claim = Column(Text, nullable=False)
    supporting_data = Column(JSON, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)

    source_algorithm = Column(String(128), nullable=False)
    source_features = Column(JSON, nullable=True)
    source_video_ids = Column(JSON, nullable=True)

    is_complete = Column(Boolean, default=False, nullable=False)
    completeness_score = Column(Float, nullable=True)

    expires_at = Column(DateTime, nullable=True)
    lineage_hash = Column(String(64), nullable=True)

    pipeline_execution_id = Column(Integer, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_evidence_recommendation", "recommendation_id"),
        Index("ix_evidence_creator_type", "creator_id", "evidence_type"),
        Index("ix_evidence_expiry", "expires_at"),
    )


class EvidenceCompletenessLog(Base):
    __tablename__ = "evidence_completeness_logs"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    recommendation_id = Column(
        Integer,
        ForeignKey("creator_recommendations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    total_required = Column(Integer, nullable=False)
    total_present = Column(Integer, nullable=False)
    missing_types = Column(JSON, nullable=True)
    completeness_score = Column(Float, nullable=False)
    is_sufficient = Column(Boolean, nullable=False, default=False)

    pipeline_execution_id = Column(Integer, nullable=True)

    computed_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_comp_log_recommendation", "recommendation_id"),
    )
