from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.intelligence_v2.feature_store_repository import FeatureStoreRepository

FEATURE_STORE_VERSION = "2.1"


class FeatureStoreService:

    @staticmethod
    def store_feature(
        db: Session,
        creator_id: int,
        feature_name: str,
        feature_category: str,
        value: Any,
        confidence: float,
        data_source: str,
        algorithm_version: str | None = None,
        pipeline_execution_id: int | None = None,
        metadata: dict | None = None,
    ) -> dict:
        feature_version = algorithm_version or FEATURE_STORE_VERSION
        record = FeatureStoreRepository.store_feature(
            db=db,
            creator_id=creator_id,
            feature_name=feature_name,
            feature_category=feature_category,
            feature_version=feature_version,
            value=value,
            confidence=confidence,
            data_source=data_source,
            algorithm_version=algorithm_version or FEATURE_STORE_VERSION,
            pipeline_execution_id=pipeline_execution_id,
            metadata_json=metadata,
        )
        return {
            "id": record.id,
            "feature_name": record.feature_name,
            "feature_category": record.feature_category,
            "feature_version": record.feature_version,
            "value": value,
            "confidence": record.confidence,
            "data_source": record.data_source,
            "computed_at": record.computed_at.isoformat() if record.computed_at else None,
        }

    @staticmethod
    def record_lineage(
        db: Session,
        creator_id: int,
        output_feature: str,
        input_features: list[dict],
        transformation: str,
        algorithm_version: str,
        confidence_aggregation: str = "min",
    ) -> dict:
        output_version = algorithm_version
        record = FeatureStoreRepository.record_lineage(
            db=db,
            creator_id=creator_id,
            output_feature=output_feature,
            output_version=output_version,
            input_features=input_features,
            transformation=transformation,
            algorithm_version=algorithm_version,
            confidence_aggregation=confidence_aggregation,
        )
        return {
            "id": record.id,
            "output_feature": record.output_feature,
            "output_version": record.output_version,
            "transformation": record.transformation,
            "algorithm_version": record.algorithm_version,
            "computed_at": record.computed_at.isoformat() if record.computed_at else None,
        }

    @staticmethod
    def get_latest(db: Session, creator_id: int, feature_name: str) -> dict | None:
        record = FeatureStoreRepository.get_latest_feature(db, creator_id, feature_name)
        if not record:
            return None
        return FeatureStoreService._record_to_dict(record)

    @staticmethod
    def get_history(
        db: Session,
        creator_id: int,
        feature_name: str,
        limit: int = 100,
    ) -> list[dict]:
        records = FeatureStoreRepository.get_feature_history(db, creator_id, feature_name, limit)
        return [FeatureStoreService._record_to_dict(r) for r in records]

    @staticmethod
    def get_lineage(
        db: Session,
        creator_id: int,
        feature_name: str,
    ) -> list[dict]:
        records = FeatureStoreRepository.get_lineage(db, creator_id, feature_name)
        return [
            {
                "id": r.id,
                "output_feature": r.output_feature,
                "output_version": r.output_version,
                "input_features": r.input_features,
                "transformation": r.transformation,
                "algorithm_version": r.algorithm_version,
                "computed_at": r.computed_at.isoformat() if r.computed_at else None,
            }
            for r in records
        ]

    @staticmethod
    def get_provenance(db: Session, creator_id: int, feature_name: str) -> dict:
        latest = FeatureStoreService.get_latest(db, creator_id, feature_name)
        lineage = FeatureStoreService.get_lineage(db, creator_id, feature_name)
        history = FeatureStoreService.get_history(db, creator_id, feature_name, limit=5)

        return {
            "feature": feature_name,
            "current": latest,
            "lineage": lineage,
            "recent_history": history,
            "provenance_chain": FeatureStoreService._build_provenance_chain(lineage),
        }

    @staticmethod
    def check_freshness(
        db: Session,
        creator_id: int,
        feature_names: list[str],
        max_age_hours: int = 24,
    ) -> dict:
        results = {}
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for name in feature_names:
            record = FeatureStoreRepository.get_latest_feature(db, creator_id, name)
            if not record:
                results[name] = {"fresh": False, "age_hours": None, "reason": "never_computed"}
                continue
            age = (now - record.computed_at).total_seconds() / 3600 if record.computed_at else None
            results[name] = {
                "fresh": age is not None and age <= max_age_hours,
                "age_hours": round(age, 2) if age is not None else None,
                "computed_at": record.computed_at.isoformat() if record.computed_at else None,
            }
        return results

    @staticmethod
    def _record_to_dict(record) -> dict:
        value = record.value_float
        if value is None:
            value = record.value_string
        if value is None:
            value = record.value_json
        return {
            "id": record.id,
            "feature_name": record.feature_name,
            "feature_category": record.feature_category,
            "feature_version": record.feature_version,
            "value": value,
            "confidence": record.confidence,
            "data_source": record.data_source,
            "algorithm_version": record.algorithm_version,
            "pipeline_execution_id": record.pipeline_execution_id,
            "computed_at": record.computed_at.isoformat() if record.computed_at else None,
        }

    @staticmethod
    def _build_provenance_chain(lineage: list[dict]) -> list[dict]:
        chain = []
        seen = set()
        for entry in lineage:
            for inp in (entry.get("input_features") or []):
                inp_name = inp.get("feature") if isinstance(inp, dict) else inp
                if inp_name not in seen:
                    seen.add(inp_name)
                    chain.append({
                        "feature": inp_name,
                        "transformation": entry.get("transformation"),
                        "algorithm": entry.get("algorithm_version"),
                    })
        return chain
