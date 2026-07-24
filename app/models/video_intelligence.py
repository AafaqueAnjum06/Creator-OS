from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy import JSON
from sqlalchemy.orm import relationship

from app.models.base import Base


class VideoIntelligence(Base):
    __tablename__ = "video_intelligence"

    id = Column(Integer, primary_key=True)

    video_id = Column(
        Integer,
        ForeignKey("videos.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel_id = Column(
        Integer,
        ForeignKey("channels.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    topic = Column(String(255), nullable=True)
    sub_topics = Column(JSON, nullable=True)
    content_format = Column(String(100), nullable=True)
    target_audience = Column(String(255), nullable=True)
    difficulty_level = Column(String(50), nullable=True)
    hook_type = Column(String(100), nullable=True)
    structure_pattern = Column(JSON, nullable=True)
    style = Column(String(100), nullable=True)
    emotional_trigger = Column(String(100), nullable=True)
    keywords = Column(JSON, nullable=True)

    ai_summary = Column(Text, nullable=True)
    ai_reasoning = Column(Text, nullable=True)
    performance_context = Column(String(50), nullable=True)
    confidence_score = Column(Float, default=0.0, nullable=False)
    extraction_version = Column(String(20), default="1.0", nullable=False)

    content_hash = Column(String(64), nullable=True, index=True)

    extracted_at = Column(DateTime, nullable=True)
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

    video = relationship("Video", back_populates="intelligence", uselist=False)
    user = relationship("User", backref="video_intelligence")
    channel = relationship("Channel", backref="video_intelligence")
