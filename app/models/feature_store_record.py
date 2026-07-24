from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
)

from app.models.base import Base


class FeatureStoreRecord(Base):
    __tablename__ = "feature_store_records"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    feature_name = Column(String(128), nullable=False, index=True)
    feature_category = Column(String(64), nullable=False, index=True)
    feature_version = Column(String(32), nullable=False)

    value_float = Column(Float, nullable=True)
    value_string = Column(String(1024), nullable=True)
    value_json = Column(JSON, nullable=True)

    confidence = Column(Float, default=0.0, nullable=False)
    data_source = Column(String(128), nullable=False)
    algorithm_version = Column(String(32), nullable=False)
    pipeline_execution_id = Column(Integer, nullable=True)

    metadata_json = Column(JSON, nullable=True)

    computed_at = Column(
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
        Index("ix_feature_store_lookup", "creator_id", "feature_category", "feature_name"),
        Index("ix_feature_store_versioned", "creator_id", "feature_name", "feature_version"),
        Index("ix_feature_store_freshness", "creator_id", "computed_at"),
    )


class FeatureLineageRecord(Base):
    __tablename__ = "feature_lineage_records"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    output_feature = Column(String(128), nullable=False)
    output_version = Column(String(32), nullable=False)

    input_features = Column(JSON, nullable=False)
    transformation = Column(String(256), nullable=False)
    algorithm_version = Column(String(32), nullable=False)

    confidence_aggregation = Column(String(64), nullable=False)

    computed_at = Column(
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
        Index("ix_lineage_output", "creator_id", "output_feature", "output_version"),
    )
