from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.models.base import Base


class CreatorProfileIntelligence(Base):
    __tablename__ = "creator_profile_intelligence"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    profile_data = Column(JSON, nullable=True)

    confidence_score = Column(Float, default=0.0, nullable=False)

    knowledge_count = Column(Integer, default=0, nullable=False)

    last_updated_at = Column(DateTime, nullable=True)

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

    creator = relationship("User", backref="creator_profile_intelligence")
