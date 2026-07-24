from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LLMUsageLog(Base):
    __tablename__ = "llm_usage_logs"

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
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

    task_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    tokens_input: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    tokens_output: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    latency_ms: Mapped[int] = mapped_column(
        Integer,
        default=0,
    )

    success: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        index=True,
    )
