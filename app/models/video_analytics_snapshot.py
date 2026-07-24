from datetime import datetime, timezone

from sqlalchemy import BigInteger
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class VideoAnalyticsSnapshot(Base):
    __tablename__ = "video_analytics_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)

    views: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    likes: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    comments: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    fetched_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        index=True
    )

    snapshot_source: Mapped[str] = mapped_column(
        String(32),
        default="SYNCED",
        nullable=False,
    )

    confidence_score: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
    )

    video_id: Mapped[int] = mapped_column(
        ForeignKey("videos.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    video = relationship(
        "Video",
        back_populates="snapshots"
    )