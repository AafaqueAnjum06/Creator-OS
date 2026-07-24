from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Boolean
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)

    youtube_video_id: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    title: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    duration: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    published_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        index=True
    )

    thumbnail_url: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    channel_id: Mapped[int] = mapped_column(
        ForeignKey("channels.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    channel = relationship(
        "Channel",
        back_populates="videos"
    )

    analytics = relationship(
    "VideoAnalytics",
    back_populates="video",
    uselist=False,
    cascade="all, delete-orphan"
    )

    snapshots = relationship(
    "VideoAnalyticsSnapshot",
    back_populates="video",
    cascade="all, delete-orphan"
    )

    intelligence = relationship(
    "VideoIntelligence",
    back_populates="video",
    uselist=False,
    cascade="all, delete-orphan"
    )