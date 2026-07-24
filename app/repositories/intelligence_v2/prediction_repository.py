from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.prediction_record import PredictionRecord


class PredictionRepository:

    @staticmethod
    def create(
        db: Session,
        creator_id: int,
        prediction_type: str,
        prediction_version: str,
        predicted_value: float,
        confidence: float,
        forecast_method: str,
        confidence_interval_low: float | None = None,
        confidence_interval_high: float | None = None,
        factors: dict | None = None,
        pipeline_execution_id: int | None = None,
    ) -> PredictionRecord:
        record = PredictionRecord(
            creator_id=creator_id,
            prediction_type=prediction_type,
            prediction_version=prediction_version,
            predicted_value=predicted_value,
            confidence=confidence,
            confidence_interval_low=confidence_interval_low,
            confidence_interval_high=confidence_interval_high,
            factors=factors,
            forecast_method=forecast_method,
            pipeline_execution_id=pipeline_execution_id,
            predicted_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)
        db.flush()
        return record

    @staticmethod
    def validate_prediction(
        db: Session,
        prediction_id: int,
        actual_outcome: float,
    ) -> PredictionRecord | None:
        record = db.query(PredictionRecord).filter(PredictionRecord.id == prediction_id).first()
        if not record:
            return None
        if record.is_validated:
            return record

        record.actual_outcome = actual_outcome
        record.is_validated = True
        record.validated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        if record.predicted_value > 0:
            error = abs(actual_outcome - record.predicted_value) / record.predicted_value
            record.prediction_error = error
            record.accuracy_score = max(0.0, 1.0 - error)
        else:
            record.prediction_error = 1.0
            record.accuracy_score = 0.0

        db.flush()
        return record

    @staticmethod
    def get_unvalidated_predictions(
        db: Session,
        creator_id: int,
        prediction_type: str | None = None,
        limit: int = 100,
    ) -> list[PredictionRecord]:
        query = db.query(PredictionRecord).filter(
            PredictionRecord.creator_id == creator_id,
            PredictionRecord.is_validated == False,
        )
        if prediction_type:
            query = query.filter(PredictionRecord.prediction_type == prediction_type)
        return query.order_by(PredictionRecord.predicted_at.asc()).limit(limit).all()

    @staticmethod
    def get_prediction_accuracy_stats(
        db: Session,
        creator_id: int,
        prediction_type: str | None = None,
        limit: int = 100,
    ) -> dict:
        query = db.query(PredictionRecord).filter(
            PredictionRecord.creator_id == creator_id,
            PredictionRecord.is_validated == True,
            PredictionRecord.accuracy_score.isnot(None),
        )
        if prediction_type:
            query = query.filter(PredictionRecord.prediction_type == prediction_type)

        validated = query.order_by(PredictionRecord.validated_at.desc()).limit(limit).all()

        if not validated:
            return {
                "accuracy": None,
                "count": 0,
                "prediction_type": prediction_type,
                "by_type": {},
            }

        scores = [r.accuracy_score for r in validated if r.accuracy_score is not None]
        avg_accuracy = sum(scores) / len(scores) if scores else 0.0

        by_type: dict[str, list[float]] = {}
        for r in validated:
            pt = r.prediction_type
            if pt not in by_type:
                by_type[pt] = []
            if r.accuracy_score is not None:
                by_type[pt].append(r.accuracy_score)

        by_type_avg = {k: round(sum(v) / len(v), 4) for k, v in by_type.items()}

        return {
            "accuracy": round(avg_accuracy, 4),
            "count": len(validated),
            "prediction_type": prediction_type,
            "by_type": by_type_avg,
        }

    @staticmethod
    def compute_calibration(
        db: Session,
        creator_id: int,
    ) -> dict:
        validated = db.query(PredictionRecord).filter(
            PredictionRecord.creator_id == creator_id,
            PredictionRecord.is_validated == True,
            PredictionRecord.accuracy_score.isnot(None),
        ).all()

        if len(validated) < 3:
            return {"calibrated": False, "count": len(validated), "message": "Need at least 3 validated predictions"}

        avg_accuracy = sum(r.accuracy_score for r in validated) / len(validated)
        avg_confidence = sum(r.confidence for r in validated) / len(validated)
        calibration_bias = avg_confidence - avg_accuracy

        if calibration_bias > 0.1:
            recommendation = "overconfident"
        elif calibration_bias < -0.1:
            recommendation = "underconfident"
        else:
            recommendation = "well_calibrated"

        return {
            "calibrated": True,
            "count": len(validated),
            "avg_accuracy": round(avg_accuracy, 4),
            "avg_confidence": round(avg_confidence, 4),
            "calibration_bias": round(calibration_bias, 4),
            "recommendation": recommendation,
        }

    @staticmethod
    def get_recent_predictions(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[PredictionRecord]:
        return (
            db.query(PredictionRecord)
            .filter(PredictionRecord.creator_id == creator_id)
            .order_by(PredictionRecord.predicted_at.desc())
            .limit(limit)
            .all()
        )
