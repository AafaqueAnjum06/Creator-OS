import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from app.services.intelligence_v2.prediction_platform_service import PredictionPlatformService


class TestPredictionPlatformService:

    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_baseline_metrics")
    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_recent_performance_trend")
    @patch("app.services.intelligence_v2.prediction_platform_service.CreatorDecisionScoresRepository.get_by_creator_id")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.store_prediction")
    def test_predict_next_upload_insufficient_data(self, mock_store, mock_scores, mock_trend, mock_baseline):
        mock_baseline.return_value = {"total_videos": 0, "avg_views": 0}
        mock_trend.return_value = {"trend": "stable", "change_pct": 0}
        mock_scores.return_value = None

        result = PredictionPlatformService.predict_next_upload(Mock(), 1)
        assert "error" in result
        assert result["error"] == "insufficient_data"
        mock_store.assert_not_called()

    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_baseline_metrics")
    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_recent_performance_trend")
    @patch("app.services.intelligence_v2.prediction_platform_service.CreatorDecisionScoresRepository.get_by_creator_id")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.store_prediction")
    def test_predict_next_upload_with_data(self, mock_store, mock_scores, mock_trend, mock_baseline):
        mock_baseline.return_value = {"total_videos": 10, "avg_views": 5000, "avg_likes": 400}
        mock_trend.return_value = {"trend": "up", "change_pct": 10}
        mock_scores.return_value = Mock(scores={"momentum": {"score": 0.7}})

        result = PredictionPlatformService.predict_next_upload(Mock(), 1)
        assert result["prediction_type"] == "next_upload_performance"
        assert result["predicted_views"] > 0
        assert "confidence_interval" in result
        assert "factors" in result
        assert "forecast_method" in result
        mock_store.assert_called_once()

    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_baseline_metrics")
    @patch("app.services.intelligence_v2.prediction_platform_service.EvidenceEngineV2Service.get_recent_performance_trend")
    @patch("app.services.intelligence_v2.prediction_platform_service.CreatorDecisionScoresRepository.get_by_creator_id")
    @patch("app.services.intelligence_v2.prediction_platform_service.ChannelRepository.get_all_by_user_id")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.store_prediction")
    def test_predict_next_month_with_data(self, mock_store, mock_channels, mock_scores, mock_trend, mock_baseline):
        mock_baseline.return_value = {"total_videos": 20, "avg_views": 5000}
        mock_trend.return_value = {"trend": "up", "change_pct": 5}
        mock_scores.return_value = Mock(scores={
            "upload_consistency": {"score": 0.8, "videos_per_week": 2.0},
            "momentum": {"score": 0.7},
        })
        mock_channels.return_value = [Mock(subscriber_count=10000, view_count=500000)]

        result = PredictionPlatformService.predict_next_month(Mock(), 1)
        assert result["prediction_type"] == "next_month_forecast"
        assert result["predicted_uploads"] > 0
        assert result["predicted_total_views"] > 0
        assert "predicted_subscriber_gain" in result
        mock_store.assert_called_once()

    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.get_unvalidated_predictions")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.validate_prediction")
    def test_validate_prediction_no_history(self, mock_validate, mock_get_unvalidated):
        mock_get_unvalidated.return_value = []
        result = PredictionPlatformService.validate_prediction(Mock(), 1, "next_upload_performance", 5000)
        assert result["validated"] is False
        mock_validate.assert_not_called()

    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.get_unvalidated_predictions")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.validate_prediction")
    def test_validate_prediction_with_history(self, mock_validate, mock_get_unvalidated):
        mock_get_unvalidated.return_value = [
            {"id": 1, "prediction_type": "next_upload_performance", "predicted_value": 10000.0, "confidence": 0.7}
        ]
        mock_validate.return_value = {
            "validated": True, "prediction_id": 1, "prediction_type": "next_upload_performance",
            "predicted_value": 10000.0, "actual_outcome": 9000.0, "accuracy": 0.9,
        }
        result = PredictionPlatformService.validate_prediction(Mock(), 1, "next_upload_performance", 9000)
        assert result["validated"] is True
        mock_validate.assert_called_once()

    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.get_accuracy_stats")
    def test_get_prediction_accuracy_no_data(self, mock_stats):
        mock_stats.return_value = {"accuracy": None, "count": 0}
        result = PredictionPlatformService.get_prediction_accuracy(Mock(), 1)
        assert result["accuracy"] is None

    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.compute_calibration")
    def test_calibrate_confidence_insufficient_data(self, mock_calibrate):
        mock_calibrate.return_value = {"calibrated": False, "count": 0, "message": "Need at least 3 validated predictions"}
        result = PredictionPlatformService.calibrate_confidence(Mock(), 1)
        assert result["calibrated"] is False

    def test_predict_topic_performance_no_data(self):
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.all.return_value = []
        result = PredictionPlatformService.predict_topic_performance(mock_db, 1, "python")
        assert "error" in result

    @patch("app.services.intelligence_v2.prediction_platform_service.ChannelRepository.get_all_by_user_id")
    @patch("app.services.intelligence_v2.prediction_platform_service.PredictionValidationService.store_prediction")
    def test_predict_growth_trajectory_insufficient_data(self, mock_store, mock_channels):
        mock_channels.return_value = []
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = []
        result = PredictionPlatformService.predict_growth_trajectory(mock_db, 1, 6)
        assert "error" in result
        mock_store.assert_not_called()
