import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from app.services.intelligence_v2.decision_engine_v2_service import DecisionEngineV2Service


class TestDecisionEngineV2Service:

    def setup_method(self):
        self.mock_videos = [
            {"id": 1, "title": "How to Code in Python", "published_at": datetime(2025, 1, 1, tzinfo=timezone.utc), "duration": 600, "views": 5000, "likes": 400, "comments": 50},
            {"id": 2, "title": "Python Tips and Tricks", "published_at": datetime(2025, 2, 1, tzinfo=timezone.utc), "duration": 300, "views": 3000, "likes": 250, "comments": 30},
            {"id": 3, "title": "JavaScript for Beginners", "published_at": datetime(2025, 3, 1, tzinfo=timezone.utc), "duration": 900, "views": 8000, "likes": 600, "comments": 80},
            {"id": 4, "title": "Advanced React Patterns", "published_at": datetime(2025, 4, 1, tzinfo=timezone.utc), "duration": 1200, "views": 12000, "likes": 900, "comments": 120},
            {"id": 5, "title": "CSS Grid Masterclass", "published_at": datetime(2025, 5, 1, tzinfo=timezone.utc), "duration": 480, "views": 2000, "likes": 150, "comments": 20},
        ]
        self.mock_intelligence = [
            Mock(topic="python", content_format="tutorial", target_audience="beginners", difficulty_level="beginner", video_id=1),
            Mock(topic="python", content_format="tips", target_audience="intermediate", difficulty_level="intermediate", video_id=2),
            Mock(topic="javascript", content_format="tutorial", target_audience="beginners", difficulty_level="beginner", video_id=3),
            Mock(topic="react", content_format="tutorial", target_audience="advanced", difficulty_level="advanced", video_id=4),
            Mock(topic="css", content_format="tutorial", target_audience="beginners", difficulty_level="beginner", video_id=5),
        ]

    def test_empty_scores_all_keys_present(self):
        scores = DecisionEngineV2Service._empty_scores()
        expected_keys = [
            "topic_opportunity", "series_opportunity", "publishing_time",
            "retention_opportunity", "ctr_opportunity", "content_gap",
            "audience_expansion", "growth_risk", "burnout_risk",
            "upload_consistency", "novelty", "evergreen", "momentum",
            "virality_probability", "subscriber_gain_estimate", "revenue_potential",
            "trend_sustainability", "experiment_opportunity", "topic_saturation",
            "audience_maturity", "content_decay_rate",
        ]
        for key in expected_keys:
            assert key in scores
            assert scores[key]["score"] == 0.0

    def test_topic_opportunity_insufficient_data(self):
        result = DecisionEngineV2Service._compute_topic_opportunity([], [])
        assert result["score"] == 0.0
        assert result["explanation"] == "insufficient_data"

    def test_topic_opportunity_with_data(self):
        result = DecisionEngineV2Service._compute_topic_opportunity(self.mock_videos, self.mock_intelligence)
        assert "score" in result
        assert "top_opportunities" in result

    def test_publishing_time_insufficient_data(self):
        result = DecisionEngineV2Service._compute_publishing_time_score(self.mock_videos[:2])
        assert result["score"] == 0.0

    def test_publishing_time_with_data(self):
        result = DecisionEngineV2Service._compute_publishing_time_score(self.mock_videos)
        assert "best_day" in result
        assert result["score"] >= 0

    def test_retention_opportunity_insufficient_data(self):
        result = DecisionEngineV2Service._compute_retention_opportunity(self.mock_videos[:1])
        assert result["score"] == 0.0

    def test_retention_opportunity_with_mixed_durations(self):
        result = DecisionEngineV2Service._compute_retention_opportunity(self.mock_videos)
        assert "optimal_duration" in result
        assert result["score"] >= 0

    def test_ctr_opportunity_with_data(self):
        result = DecisionEngineV2Service._compute_ctr_opportunity(self.mock_videos)
        assert "avg_high_ctr" in result
        assert "avg_low_ctr" in result

    def test_content_gap_insufficient_data(self):
        result = DecisionEngineV2Service._compute_content_gap_score([], [])
        assert result["score"] == 0.0

    def test_growth_risk_insufficient_data(self):
        result = DecisionEngineV2Service._compute_growth_risk_score([])
        assert result["score"] == 0.0

    def test_growth_risk_with_data(self):
        videos = self.mock_videos[:]
        videos.append({"id": 6, "title": "Video 6", "published_at": datetime(2025, 6, 1, tzinfo=timezone.utc), "duration": 600, "views": 7000, "likes": 500, "comments": 60})
        result = DecisionEngineV2Service._compute_growth_risk_score(videos)
        assert "views_trend" in result

    def test_burnout_risk_with_data(self):
        result = DecisionEngineV2Service._compute_burnout_risk(self.mock_videos)
        assert "avg_gap_days" in result

    def test_upload_consistency_with_data(self):
        result = DecisionEngineV2Service._compute_upload_consistency_score(self.mock_videos)
        assert "videos_per_week" in result

    def test_novelty_with_data(self):
        result = DecisionEngineV2Service._compute_novelty_score(self.mock_videos, self.mock_intelligence)
        assert "days_since_fresh_topic" in result or result["score"] == 0.0

    def test_momentum_with_data(self):
        videos = self.mock_videos[:]
        videos.append({"id": 6, "title": "Video 6", "published_at": datetime(2025, 6, 1, tzinfo=timezone.utc), "duration": 600, "views": 7000, "likes": 500, "comments": 60})
        result = DecisionEngineV2Service._compute_momentum_score(videos)
        assert "momentum_pct" in result

    def test_virality_probability_with_data(self):
        result = DecisionEngineV2Service._compute_virality_probability(self.mock_videos)
        assert "outlier_count" in result

    def test_audience_maturity_with_channels(self):
        mock_channels = [Mock(subscriber_count=50000)]
        result = DecisionEngineV2Service._compute_audience_maturity(self.mock_videos, mock_channels)
        assert "total_subscribers" in result
        assert result["total_subscribers"] == 50000

    def test_content_decay_rate_insufficient_data(self):
        result = DecisionEngineV2Service._compute_content_decay_rate([])
        assert result["score"] == 0.0

    def test_score_definitions_are_documented(self):
        for key, definition in DecisionEngineV2Service.SCORE_DEFINITIONS.items():
            assert "formula" in definition
            assert "inputs" in definition
            assert "range" in definition
            assert "rationale" in definition
