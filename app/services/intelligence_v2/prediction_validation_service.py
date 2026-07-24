from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.intelligence_v2.prediction_repository import PredictionRepository
from app.repositories.intelligence_v2.feature_store_repository import FeatureStoreRepository

PREDICTION_VALIDATION_VERSION = "2.1"

REQUIRED_FOR_CALIBRATION = 3


class PredictionValidationService:

    @staticmethod
    def store_prediction(
        db: Session,
        creator_id: int,
        prediction_type: str,
        predicted_value: float,
        confidence: float,
        forecast_method: str,
        confidence_interval_low: float | None = None,
        confidence_interval_high: float | None = None,
        factors: dict | None = None,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        record = PredictionRepository.create(
            db=db,
            creator_id=creator_id,
            prediction_type=prediction_type,
            prediction_version=PREDICTION_VALIDATION_VERSION,
            predicted_value=predicted_value,
            confidence=confidence,
            forecast_method=forecast_method,
            confidence_interval_low=confidence_interval_low,
            confidence_interval_high=confidence_interval_high,
            factors=factors,
            pipeline_execution_id=pipeline_execution_id,
        )

        lookup_key = f"prediction_{prediction_type}_latest"
        FeatureStoreRepository.store_feature(
            db=db,
            creator_id=creator_id,
            feature_name=lookup_key,
            feature_category="predictions",
            feature_version=PREDICTION_VALIDATION_VERSION,
            value=predicted_value,
            confidence=confidence,
            data_source="prediction_validation_service",
            algorithm_version=PREDICTION_VALIDATION_VERSION,
            pipeline_execution_id=pipeline_execution_id,
            metadata_json={
                "prediction_type": prediction_type,
                "forecast_method": forecast_method,
                "confidence_interval": {"low": confidence_interval_low, "high": confidence_interval_high},
                "factors": factors,
                "prediction_id": record.id,
            },
        )

        return {
            "id": record.id,
            "prediction_type": record.prediction_type,
            "predicted_value": record.predicted_value,
            "confidence": record.confidence,
            "forecast_method": record.forecast_method,
            "predicted_at": record.predicted_at.isoformat() if record.predicted_at else None,
        }

    @staticmethod
    def validate_prediction(
        db: Session,
        creator_id: int,
        prediction_id: int,
        actual_outcome: float,
    ) -> dict:
        record = PredictionRepository.validate_prediction(
            db=db,
            prediction_id=prediction_id,
            actual_outcome=actual_outcome,
        )
        if not record:
            return {"error": "not_found", "message": "Prediction not found"}
        if record.is_validated and record.id != prediction_id:
            return {"message": "Prediction was already validated", "accuracy": record.accuracy_score}

        logger.info(
            "PredictionValidation: creator_id=%d type=%s predicted=%f actual=%f accuracy=%s",
            creator_id, record.prediction_type, record.predicted_value,
            actual_outcome, record.accuracy_score,
        )

        return {
            "validated": True,
            "prediction_id": record.id,
            "prediction_type": record.prediction_type,
            "predicted_value": record.predicted_value,
            "actual_outcome": actual_outcome,
            "accuracy": record.accuracy_score,
            "error": record.prediction_error,
        }

    @staticmethod
    def get_accuracy_stats(
        db: Session,
        creator_id: int,
        prediction_type: str | None = None,
    ) -> dict:
        return PredictionRepository.get_prediction_accuracy_stats(
            db=db,
            creator_id=creator_id,
            prediction_type=prediction_type,
        )

    @staticmethod
    def compute_calibration(
        db: Session,
        creator_id: int,
    ) -> dict:
        return PredictionRepository.compute_calibration(db=db, creator_id=creator_id)

    @staticmethod
    def get_recent_predictions(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[dict]:
        records = PredictionRepository.get_recent_predictions(db, creator_id, limit)
        return [
            {
                "id": r.id,
                "prediction_type": r.prediction_type,
                "predicted_value": r.predicted_value,
                "confidence": r.confidence,
                "confidence_interval": {
                    "low": r.confidence_interval_low,
                    "high": r.confidence_interval_high,
                },
                "is_validated": r.is_validated,
                "actual_outcome": r.actual_outcome,
                "accuracy_score": r.accuracy_score,
                "forecast_method": r.forecast_method,
                "predicted_at": r.predicted_at.isoformat() if r.predicted_at else None,
            }
            for r in records
        ]

    @staticmethod
    def get_unvalidated_predictions(
        db: Session,
        creator_id: int,
        prediction_type: str | None = None,
    ) -> list[dict]:
        records = PredictionRepository.get_unvalidated_predictions(
            db, creator_id, prediction_type
        )
        return [
            {
                "id": r.id,
                "prediction_type": r.prediction_type,
                "predicted_value": r.predicted_value,
                "confidence": r.confidence,
                "predicted_at": r.predicted_at.isoformat() if r.predicted_at else None,
            }
            for r in records
        ]

    @staticmethod
    def get_performance_metrics(db: Session, creator_id: int) -> dict:
        stats = PredictionRepository.get_prediction_accuracy_stats(db, creator_id)
        calibration = PredictionRepository.compute_calibration(db, creator_id)

        return {
            "overall_accuracy": stats.get("accuracy"),
            "validated_count": stats.get("count", 0),
            "by_type": stats.get("by_type", {}),
            "calibration": calibration,
            "requires_calibration": stats.get("count", 0) >= REQUIRED_FOR_CALIBRATION,
        }
