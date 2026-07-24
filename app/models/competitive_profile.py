from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Index
from sqlalchemy import JSON

from app.models.base import Base


class CompetitiveProfile(Base):
    __tablename__ = "competitive_profiles"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name = Column(String(255), nullable=False)
    niche = Column(String(128), nullable=False)

    avg_views = Column(Float, default=0.0, nullable=False)
    avg_ctr = Column(Float, default=0.0, nullable=False)
    avg_retention = Column(Float, default=0.0, nullable=False)
    upload_frequency = Column(Float, default=0.0, nullable=False)

    total_subs = Column(Integer, default=0, nullable=False)
    total_videos = Column(Integer, default=0, nullable=False)
    total_views = Column(Integer, default=0, nullable=False)

    topics = Column(JSON, nullable=False, default=list)
    formats = Column(JSON, nullable=False, default=list)
    hook_styles = Column(JSON, nullable=False, default=list)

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
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_competitive_profile_creator", "creator_id"),
    )
