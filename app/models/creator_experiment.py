from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorExperiment(Base):
    __tablename__ = "creator_experiments"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    video_id = Column(
        Integer,
        ForeignKey("videos.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    experiment_type = Column(String(64), nullable=False)

    hypothesis = Column(Text, nullable=False)

    expected_outcome = Column(JSON, nullable=True)

    actual_outcome = Column(JSON, nullable=True)

    status = Column(String(32), default="planned", nullable=False)

    validation = Column(String(32), nullable=True)

    confidence_score = Column(Float, default=0.0, nullable=False)

    learning_summary = Column(Text, nullable=True)

    evaluated_at = Column(DateTime, nullable=True)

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

    creator = relationship("User", backref="creator_experiments")
    video = relationship("Video", backref="creator_experiments")

    __table_args__ = (
        Index("ix_experiment_creator_status", "creator_id", "status"),
        Index("ix_experiment_creator_type", "creator_id", "experiment_type"),
        Index("ix_experiment_creator_video", "creator_id", "video_id"),
    )

    EXPERIMENT_TYPES = frozenset({
        "content_format",
        "hook_type",
        "topic",
        "style",
        "difficulty_level",
        "audience_targeting",
        "structure_pattern",
        "cta_strategy",
        "general",
    })

    STATUSES = frozenset({
        "planned",
        "in_progress",
        "evaluated",
        "failed",
    })

    VALIDATIONS = frozenset({
        "validated",
        "partially_validated",
        "failed",
    })
