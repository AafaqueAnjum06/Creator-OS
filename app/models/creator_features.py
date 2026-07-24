from datetime import datetime, timezone

from sqlalchemy import BigInteger
from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorFeatures(Base):
    __tablename__ = "creator_features"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    niche: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    avg_views: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    median_views: Mapped[int] = mapped_column(
        BigInteger,
        default=0
    )

    avg_ctr: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    avg_retention: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    avg_video_duration: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    best_topics: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    worst_topics: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    best_upload_days: Mapped[list] = mapped_column(
        JSON,
        default=list
    )

    best_upload_time: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    content_style: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    growth_pattern: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    audience_behavior: Mapped[dict] = mapped_column(
        JSON,
        default=dict
    )

    last_analysis_hash: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    user = relationship(
        "User",
        back_populates="creator_features"
    )
