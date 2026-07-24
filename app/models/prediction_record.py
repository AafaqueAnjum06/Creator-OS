from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
)

from app.models.base import Base


class PredictionRecord(Base):
    __tablename__ = "prediction_records"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    prediction_type = Column(String(64), nullable=False, index=True)
    prediction_version = Column(String(32), nullable=False)

    predicted_value = Column(Float, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    confidence_interval_low = Column(Float, nullable=True)
    confidence_interval_high = Column(Float, nullable=True)

    factors = Column(JSON, nullable=True)
    forecast_method = Column(String(64), nullable=False)

    is_validated = Column(Boolean, default=False, nullable=False)
    actual_outcome = Column(Float, nullable=True)
    accuracy_score = Column(Float, nullable=True)
    prediction_error = Column(Float, nullable=True)

    validated_at = Column(DateTime, nullable=True)

    pipeline_execution_id = Column(Integer, nullable=True)

    predicted_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_prediction_creator_type", "creator_id", "prediction_type"),
        Index("ix_prediction_validation", "creator_id", "is_validated"),
        Index("ix_prediction_accuracy", "creator_id", "accuracy_score"),
    )
