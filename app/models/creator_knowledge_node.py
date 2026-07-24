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


class CreatorKnowledgeNode(Base):
    __tablename__ = "creator_knowledge_nodes"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    knowledge_type = Column(String(64), nullable=False)

    claim = Column(Text, nullable=False)

    conditions = Column(JSON, nullable=True)

    evidence_count = Column(Integer, default=0, nullable=False)
    supporting_video_ids = Column(JSON, nullable=True)

    impact_score = Column(Float, default=0.0, nullable=False)
    confidence_score = Column(Float, default=0.0, nullable=False)

    validation_count = Column(Integer, default=0, nullable=False)
    last_validated_at = Column(DateTime, nullable=True)
    first_detected_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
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

    creator = relationship("User", backref="creator_knowledge_nodes")

    __table_args__ = (
        Index("ix_knowledge_creator_type", "creator_id", "knowledge_type"),
        Index("ix_knowledge_creator_confidence", "creator_id", "confidence_score"),
    )

    KNOWLEDGE_TYPES = frozenset({
        "winning_pattern",
        "losing_pattern",
        "audience_insight",
        "content_strategy",
        "structure_insight",
    })
