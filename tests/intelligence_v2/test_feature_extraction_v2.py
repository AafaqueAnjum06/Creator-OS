import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from app.services.intelligence_v2.feature_extraction_v2 import FeatureExtractionEngineV2


class TestFeatureExtractionEngineV2:

    def setup_method(self):
        self.mock_videos = [
            {"id": 1, "title": "How to Code in Python", "published_at": datetime(2025, 1, 1, tzinfo=timezone.utc), "duration": 600, "views": 5000, "likes": 400, "comments": 50},
            {"id": 2, "title": "Python Tips and Tricks", "published_at": datetime(2025, 2, 1, tzinfo=timezone.utc), "duration": 300, "views": 3000, "likes": 250, "comments": 30},
            {"id": 3, "title": "JavaScript for Beginners", "published_at": datetime(2025, 3, 1, tzinfo=timezone.utc), "duration": 900, "views": 8000, "likes": 600, "comments": 80},
        ]

    def test_extract_upload_features(self):
        features = FeatureExtractionEngineV2._extract_upload_features(self.mock_videos)
        assert features["total_videos"] == 3
        assert "videos_per_week" in features
        assert "avg_gap_days" in features

    def test_extract_upload_features_empty(self):
        features = FeatureExtractionEngineV2._extract_upload_features([])
        assert features["total_videos"] == 0

    def test_extract_title_features(self):
        features = FeatureExtractionEngineV2._extract_title_features(self.mock_videos)
        assert "avg_title_length" in features
        assert features["avg_title_length"] > 0

    def test_extract_ctr_signals(self):
        features = FeatureExtractionEngineV2._extract_ctr_signals(self.mock_videos)
        assert "avg_ctr" in features
        assert 0 < features["avg_ctr"] < 1

    def test_extract_engagement_patterns(self):
        features = FeatureExtractionEngineV2._extract_engagement_patterns(self.mock_videos)
        assert "avg_like_rate" in features
        assert "avg_comment_rate" in features

    def test_compute_feature_confidence_null_value(self):
        confidence = FeatureExtractionEngineV2._compute_feature_confidence("test", None, [])
        assert confidence == 0.0

    def test_compute_feature_confidence_few_data(self):
        confidence = FeatureExtractionEngineV2._compute_feature_confidence("test", 100, [])
        assert confidence == 0.3

    def test_compute_feature_confidence_some_data(self):
        confidence = FeatureExtractionEngineV2._compute_feature_confidence("test", 100, [{"id": 1}, {"id": 2}, {"id": 3}])
        assert confidence == 0.6

    def test_extract_virality_indicators_insufficient(self):
        features = FeatureExtractionEngineV2._extract_virality_indicators(self.mock_videos)
        assert features == {}

    def test_extract_virality_indicators_with_enough_data(self):
        videos = self.mock_videos[:]
        for i in range(6, 11):
            videos.append({"id": i, "title": f"Video {i}", "published_at": datetime(2025, i, 1, tzinfo=timezone.utc), "duration": 300, "views": 1000 * i, "likes": 100 * i, "comments": 10 * i})
        features = FeatureExtractionEngineV2._extract_virality_indicators(videos)
        assert "skew" in features
        assert "max_vs_avg_ratio" in features

    def test_extract_publishing_rhythm(self):
        features = FeatureExtractionEngineV2._extract_publishing_rhythm(self.mock_videos)
        assert "best_upload_day" in features
        assert "avg_uploads_per_month" in features
