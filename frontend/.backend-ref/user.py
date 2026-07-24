from datetime import datetime, timezone

from sqlalchemy import DateTime
from sqlalchemy import String
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.models.base import Base
from sqlalchemy.orm import relationship


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    google_id: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False
    )

    name: Mapped[str] = mapped_column(
        String,
        nullable=False
    )

    picture: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    google_refresh_token: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    channels = relationship(
        "Channel",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    creator_features = relationship(
        "CreatorFeatures",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    ai_insights = relationship(
        "AIInsight",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    recommendations = relationship(
        "Recommendation",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    creator_analysis_runs = relationship(
        "CreatorAnalysisRun",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    background_jobs = relationship(
        "BackgroundJob",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    creator_score = relationship(
        "CreatorScore",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )