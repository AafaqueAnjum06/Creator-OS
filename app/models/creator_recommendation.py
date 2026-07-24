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


class CreatorRecommendation(Base):
    __tablename__ = "creator_recommendations"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source_knowledge_ids = Column(JSON, nullable=True)

    recommendation_type = Column(String(64), nullable=False)

    title = Column(String(255), nullable=False)

    description = Column(Text, nullable=True)

    reasoning = Column(Text, nullable=True)

    expected_outcome = Column(JSON, nullable=True)

    confidence_score = Column(Float, default=0.0, nullable=False)

    status = Column(String(32), default="generated", nullable=False)

    experiment_id = Column(
        Integer,
        ForeignKey("creator_experiments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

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

    creator = relationship("User", backref="creator_recommendations")
    experiment = relationship("CreatorExperiment", backref="creator_recommendations")

    __table_args__ = (
        Index("ix_recommendation_creator_status", "creator_id", "status"),
        Index("ix_recommendation_creator_type", "creator_id", "recommendation_type"),
    )

    RECOMMENDATION_TYPES = frozenset({
        "content_strategy",
        "winning_pattern",
        "audience_insight",
        "structure_insight",
        "topic_suggestion",
        "hook_optimization",
        "cta_strategy",
    })

    STATUSES = frozenset({
        "generated",
        "accepted",
        "rejected",
        "completed",
        "expired",
    })
