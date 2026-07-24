import pytest

from app.services.intelligence_v2.prediction_validation_service import PredictionValidationService


class TestPredictionValidationService:

    def test_store_and_retrieve_prediction(self, db, sample_user):
        result = PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="moving_average",
        )
        assert result["prediction_type"] == "views_next_upload"
        assert result["predicted_value"] == 5000.0
        assert result["confidence"] == 0.75

    def test_store_prediction_with_factors(self, db, sample_user):
        factors = {"avg_views_30d": 4500, "subscriber_growth": 0.05}
        result = PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="moving_average",
            factors=factors,
        )
        assert result["predicted_value"] == 5000.0

    def test_validate_prediction(self, db, sample_user):
        stored = PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="moving_average",
        )
        validated = PredictionValidationService.validate_prediction(
            db=db, creator_id=sample_user.id,
            prediction_id=stored["id"], actual_outcome=4800.0,
        )
        assert validated["validated"] is True
        assert validated["actual_outcome"] == 4800.0
        assert validated["accuracy"] is not None

    def test_validate_prediction_exact_match(self, db, sample_user):
        stored = PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="moving_average",
        )
        validated = PredictionValidationService.validate_prediction(
            db=db, creator_id=sample_user.id,
            prediction_id=stored["id"], actual_outcome=5000.0,
        )
        assert validated["accuracy"] == 1.0

    def test_validate_nonexistent_prediction(self, db, sample_user):
        result = PredictionValidationService.validate_prediction(
            db=db, creator_id=sample_user.id,
            prediction_id=99999, actual_outcome=100.0,
        )
        assert "error" in result

    def test_get_accuracy_stats_no_predictions(self, db, sample_user):
        stats = PredictionValidationService.get_accuracy_stats(
            db=db, creator_id=sample_user.id,
        )
        assert stats["count"] == 0

    def test_get_accuracy_stats_with_validated(self, db, sample_user):
        for i in range(3):
            stored = PredictionValidationService.store_prediction(
                db=db, creator_id=sample_user.id,
                prediction_type="views_next_upload",
                predicted_value=float(100 * (i + 1)),
                confidence=0.75, forecast_method="ma",
            )
            PredictionValidationService.validate_prediction(
                db=db, creator_id=sample_user.id,
                prediction_id=stored["id"],
                actual_outcome=float(100 * (i + 1)),
            )
        stats = PredictionValidationService.get_accuracy_stats(
            db=db, creator_id=sample_user.id,
        )
        assert stats["count"] == 3
        assert stats["accuracy"] == 1.0

    def test_get_accuracy_stats_by_type(self, db, sample_user):
        stored = PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="ma",
        )
        PredictionValidationService.validate_prediction(
            db=db, creator_id=sample_user.id,
            prediction_id=stored["id"], actual_outcome=4800.0,
        )
        stats = PredictionValidationService.get_accuracy_stats(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
        )
        assert stats["count"] == 1

    def test_compute_calibration_no_data(self, db, sample_user):
        cal = PredictionValidationService.compute_calibration(
            db=db, creator_id=sample_user.id,
        )
        assert "calibrated" in cal or "bins" in cal

    def test_get_performance_metrics(self, db, sample_user):
        metrics = PredictionValidationService.get_performance_metrics(
            db=db, creator_id=sample_user.id,
        )
        assert "overall_accuracy" in metrics
        assert "validated_count" in metrics
        assert "calibration" in metrics

    def test_get_recent_predictions(self, db, sample_user):
        PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="ma",
        )
        predictions = PredictionValidationService.get_recent_predictions(
            db=db, creator_id=sample_user.id,
        )
        assert len(predictions) >= 1

    def test_get_unvalidated_predictions(self, db, sample_user):
        PredictionValidationService.store_prediction(
            db=db, creator_id=sample_user.id,
            prediction_type="views_next_upload",
            predicted_value=5000.0, confidence=0.75,
            forecast_method="ma",
        )
        unvalidated = PredictionValidationService.get_unvalidated_predictions(
            db=db, creator_id=sample_user.id,
        )
        assert len(unvalidated) >= 1
