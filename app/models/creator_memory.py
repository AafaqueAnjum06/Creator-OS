from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorMemory(Base):
    __tablename__ = "creator_memories"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    memory_type = Column(String(64), nullable=False)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    importance_score = Column(Float, default=0.5, nullable=False)
    source = Column(String(64), nullable=True)
    memory_hash = Column(String(64), nullable=False, index=True, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    user = relationship("User", backref="creator_memories")

    __table_args__ = (
        Index("ix_creator_memories_user_type", "user_id", "memory_type"),
        Index("ix_creator_memories_user_importance", "user_id", "importance_score"),
        Index("ix_creator_memories_user_hash", "user_id", "memory_hash"),
    )

    MEMORY_TYPES = frozenset({
        "content_pattern",
        "audience_behavior",
        "successful_strategy",
        "failed_strategy",
        "creator_goal",
        "ai_observation",
        "recommendation_history",
    })
