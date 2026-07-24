from datetime import datetime, timezone

from datetime import datetime, timezone

from sqlalchemy import Column, Integer, DateTime, ForeignKey, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy import JSON as SAJSON

from app.models.base import Base


class _JsonType(TypeDecorator):
    impl = SAJSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(SAJSON())


class CreatorDecisionScores(Base):
    __tablename__ = "creator_decision_scores"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )

    scores = Column(_JsonType, nullable=False, default=dict)

    computed_at = Column(DateTime, nullable=True)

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

    creator = relationship("User", backref="creator_decision_scores")
