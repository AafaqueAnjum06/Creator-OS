from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorIntelligenceSummary(Base):
    __tablename__ = "creator_intelligence_summaries"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    summary_text = Column(Text, nullable=False)

    summary_version = Column(String(20), default="1.0", nullable=False)

    source_profile_version = Column(String(20), nullable=False)

    source_profile_hash = Column(String(64), nullable=True)

    confidence_score = Column(Float, default=0.0, nullable=False)

    generated_at = Column(DateTime, nullable=True)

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

    creator = relationship("User", backref="creator_intelligence_summaries")
