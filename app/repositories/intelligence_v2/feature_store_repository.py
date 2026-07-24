from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.feature_store_record import FeatureStoreRecord, FeatureLineageRecord


class FeatureStoreRepository:

    @staticmethod
    def store_feature(
        db: Session,
        creator_id: int,
        feature_name: str,
        feature_category: str,
        feature_version: str,
        value: Any,
        confidence: float,
        data_source: str,
        algorithm_version: str,
        pipeline_execution_id: int | None = None,
        metadata_json: dict | None = None,
    ) -> FeatureStoreRecord:
        value_float = None
        value_string = None
        value_json = None
        if isinstance(value, (int, float)):
            value_float = float(value)
        elif isinstance(value, str):
            value_string = value
        else:
            value_json = value

        record = FeatureStoreRecord(
            creator_id=creator_id,
            feature_name=feature_name,
            feature_category=feature_category,
            feature_version=feature_version,
            value_float=value_float,
            value_string=value_string,
            value_json=value_json,
            confidence=confidence,
            data_source=data_source,
            algorithm_version=algorithm_version,
            pipeline_execution_id=pipeline_execution_id,
            metadata_json=metadata_json,
            computed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)
        db.flush()
        return record

    @staticmethod
    def get_latest_feature(
        db: Session,
        creator_id: int,
        feature_name: str,
    ) -> FeatureStoreRecord | None:
        return (
            db.query(FeatureStoreRecord)
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
                FeatureStoreRecord.feature_name == feature_name,
            )
            .order_by(FeatureStoreRecord.computed_at.desc())
            .first()
        )

    @staticmethod
    def get_feature_history(
        db: Session,
        creator_id: int,
        feature_name: str,
        limit: int = 100,
    ) -> list[FeatureStoreRecord]:
        return (
            db.query(FeatureStoreRecord)
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
                FeatureStoreRecord.feature_name == feature_name,
            )
            .order_by(FeatureStoreRecord.computed_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_feature_at_version(
        db: Session,
        creator_id: int,
        feature_name: str,
        feature_version: str,
    ) -> FeatureStoreRecord | None:
        return (
            db.query(FeatureStoreRecord)
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
                FeatureStoreRecord.feature_name == feature_name,
                FeatureStoreRecord.feature_version == feature_version,
            )
            .order_by(FeatureStoreRecord.computed_at.desc())
            .first()
        )

    @staticmethod
    def get_features_by_category(
        db: Session,
        creator_id: int,
        category: str,
        limit: int = 500,
    ) -> list[FeatureStoreRecord]:
        return (
            db.query(FeatureStoreRecord)
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
                FeatureStoreRecord.feature_category == category,
            )
            .order_by(FeatureStoreRecord.computed_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def record_lineage(
        db: Session,
        creator_id: int,
        output_feature: str,
        output_version: str,
        input_features: list[dict],
        transformation: str,
        algorithm_version: str,
        confidence_aggregation: str,
    ) -> FeatureLineageRecord:
        record = FeatureLineageRecord(
            creator_id=creator_id,
            output_feature=output_feature,
            output_version=output_version,
            input_features=input_features,
            transformation=transformation,
            algorithm_version=algorithm_version,
            confidence_aggregation=confidence_aggregation,
            computed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)
        db.flush()
        return record

    @staticmethod
    def get_lineage(
        db: Session,
        creator_id: int,
        output_feature: str,
    ) -> list[FeatureLineageRecord]:
        return (
            db.query(FeatureLineageRecord)
            .filter(
                FeatureLineageRecord.creator_id == creator_id,
                FeatureLineageRecord.output_feature == output_feature,
            )
            .order_by(FeatureLineageRecord.computed_at.desc())
            .all()
        )

    @staticmethod
    def get_stale_features(
        db: Session,
        creator_id: int,
        max_age_hours: int = 24,
    ) -> list[FeatureStoreRecord]:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - __import__("datetime").timedelta(hours=max_age_hours)
        latest_per_name = (
            db.query(
                FeatureStoreRecord.feature_name,
                FeatureStoreRecord.computed_at,
            )
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
            )
            .subquery()
        )
        from sqlalchemy import func
        return (
            db.query(FeatureStoreRecord)
            .filter(
                FeatureStoreRecord.creator_id == creator_id,
                FeatureStoreRecord.computed_at < cutoff,
            )
            .all()
        )

    @staticmethod
    def get_all_feature_names(
        db: Session,
        creator_id: int,
    ) -> list[str]:
        from sqlalchemy import func
        results = (
            db.query(FeatureStoreRecord.feature_name)
            .filter(FeatureStoreRecord.creator_id == creator_id)
            .distinct()
            .all()
        )
        return [r[0] for r in results]
