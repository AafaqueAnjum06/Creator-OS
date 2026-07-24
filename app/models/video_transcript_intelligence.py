from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy import JSON
from sqlalchemy.orm import relationship

from app.models.base import Base


class VideoTranscriptIntelligence(Base):
    __tablename__ = "video_transcript_intelligence"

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

    hook_analysis = Column(JSON, nullable=True)
    structure_analysis = Column(JSON, nullable=True)
    teaching_style = Column(String(50), nullable=True)
    complexity_level = Column(String(50), nullable=True)
    cta_analysis = Column(JSON, nullable=True)
    key_concepts = Column(JSON, nullable=True)
    summary = Column(Text, nullable=True)

    confidence_score = Column(Float, default=0.0, nullable=False)
    extraction_version = Column(String(20), default="1.0", nullable=False)
    transcript_hash = Column(String(64), nullable=True, index=True)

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

    video = relationship("Video", backref="transcript_intelligence", uselist=False)
    user = relationship("User", backref="video_transcript_intelligence")
    channel = relationship("Channel", backref="video_transcript_intelligence")
