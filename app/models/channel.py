from datetime import datetime

from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class Channel(Base):
    __tablename__ = "channels"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    youtube_channel_id: Mapped[str] = mapped_column(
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

    thumbnail_url: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    subscriber_count: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    video_count: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    view_count: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    last_intelligence_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )

    is_demo: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user = relationship(
        "User",
        back_populates="channels"
    )

    videos = relationship(
    "Video",
    back_populates="channel",
    cascade="all, delete-orphan"
    )
