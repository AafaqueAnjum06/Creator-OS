from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy import ForeignKey
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorAnalysisRun(Base):
    __tablename__ = "creator_analysis_runs"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    provider: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    model: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    analysis_type: Mapped[str] = mapped_column(
        String,
        default="full",
    )

    videos_analyzed: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    insights_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    recommendations_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )

    user = relationship(
        "User",
        back_populates="creator_analysis_runs",
    )
