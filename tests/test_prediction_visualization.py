from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, PropertyMock, patch

from app.models.video import Video
from app.services.prediction_visualization_service import PredictionVisualizationService


def test_build_historical_series_with_daily_and_weekly():
    daily = {
        "points": [
            {"date": "2026-01-01", "views": 100, "likes": 10, "comments": 2},
            {"date": "2026-01-02", "views": 150, "likes": 15, "comments": 3},
        ]
    }
    weekly = {"points": [{"date": "2026-W01", "views": 700, "likes": 70, "comments": 10}]}
    result = PredictionVisualizationService._build_historical_series(daily, weekly)
    assert len(result) == 2
    assert result[0]["date"] == "2026-01-01"
    assert result[0]["views"] == 100
    assert result[0]["type"] == "daily"
    assert result[0]["period"] == "historical"


def test_build_historical_series_empty():
    assert PredictionVisualizationService._build_historical_series({}, {}) == []


def test_build_forecast_points_next_upload_only():
    next_upload = {"predicted_views": 500, "predicted_likes": 50, "confidence": 0.7,
                   "confidence_interval": {"low": 300, "high": 700}}
    next_month = {"error": "no_data"}
    trajectory = {"error": "no_data"}
    result = PredictionVisualizationService._build_forecast_points(next_upload, next_month, trajectory, [])
    assert len(result) == 1
    assert result[0]["label"] == "Next Video"
    assert result[0]["views"] == 500
    assert result[0]["views_low"] == 300
    assert result[0]["views_high"] == 700
    assert result[0]["period"] == "forecast"


def test_build_forecast_points_next_month():
    next_upload = {"error": "no_data"}
    next_month = {
        "predicted_total_views": 3000,
        "predicted_subscriber_gain": 50,
        "confidence": 0.75,
        "confidence_interval": {"views_low": 2000, "views_high": 4000, "subs_low": 20, "subs_high": 80},
    }
    trajectory = {"error": "no_data"}
    result = PredictionVisualizationService._build_forecast_points(next_upload, next_month, trajectory, [])
    assert len(result) == 1
    assert result[0]["label"] == "Next Month"
    assert result[0]["views"] == 3000
    assert result[0]["subs_low"] == 20


def test_build_forecast_points_trajectory():
    next_upload = {"error": "no_data"}
    next_month = {"error": "no_data"}
    trajectory = {
        "confidence": 0.8,
        "projections": [
            {"month": 1, "projected_total_views": 5000, "projected_subscribers": 1000, "new_subscribers_this_month": 50},
            {"month": 2, "projected_total_views": 5500, "projected_subscribers": 1050, "new_subscribers_this_month": 50},
        ]
    }
    result = PredictionVisualizationService._build_forecast_points(next_upload, next_month, trajectory, [])
    assert len(result) == 2
    assert result[0]["label"] == "Month 1"
    assert result[0]["interval"] == 1
    assert result[1]["label"] == "Month 2"
    assert result[1]["interval"] == 2
    assert result[1]["confidence"] < result[0]["confidence"]


def test_build_forecast_points_all_sources():
    next_upload = {"predicted_views": 500, "predicted_likes": 50, "confidence": 0.7,
                   "confidence_interval": {"low": 300, "high": 700}}
    next_month = {
        "predicted_total_views": 3000, "predicted_subscriber_gain": 50, "confidence": 0.75,
        "confidence_interval": {"views_low": 2000, "views_high": 4000, "subs_low": 20, "subs_high": 80},
    }
    trajectory = {
        "confidence": 0.8,
        "projections": [
            {"month": 1, "projected_total_views": 5000, "projected_subscribers": 1000, "new_subscribers_this_month": 50},
        ]
    }
    result = PredictionVisualizationService._build_forecast_points(next_upload, next_month, trajectory, [])
    assert len(result) == 3
    labels = [r["label"] for r in result]
    assert "Next Video" in labels
    assert "Next Month" in labels
    assert "Month 1" in labels


def test_build_trajectory_points():
    trajectory = {
        "current_subscribers": 1000,
        "current_total_views": 50000,
        "projections": [
            {"month": 1, "projected_subscribers": 1050, "projected_total_views": 55000, "new_subscribers_this_month": 50},
            {"month": 3, "projected_subscribers": 1150, "projected_total_views": 65000, "new_subscribers_this_month": 50},
        ]
    }
    result = PredictionVisualizationService._build_trajectory_points(trajectory)
    assert len(result) == 3
    assert result[0]["date"] == "Now"
    assert result[0]["subscribers"] == 1000
    assert result[1]["date"] == "M1"
    assert result[1]["type"] == "projected"
    assert result[2]["date"] == "M3"


def test_build_trajectory_points_error():
    assert PredictionVisualizationService._build_trajectory_points({"error": "no_data"}) == []
    assert PredictionVisualizationService._build_trajectory_points("not_a_dict") == []
    assert PredictionVisualizationService._build_trajectory_points(None) == []


def test_compute_velocity_sufficient_data():
    historical = [{"type": "daily", "views": v * 10} for v in range(1, 31)]
    result = PredictionVisualizationService._compute_velocity(historical)
    assert result["daily_avg"] > 0
    assert result["weekly_avg"] > 0
    assert "trend" in result
    assert result["samples"] == 30


def test_compute_velocity_insufficient_data():
    historical = [{"type": "daily", "views": 100} for _ in range(3)]
    result = PredictionVisualizationService._compute_velocity(historical)
    assert result["trend"] == "insufficient_data"


def test_compute_velocity_up_trend():
    historical = [{"type": "daily", "views": 100 + i} for i in range(30)]
    result = PredictionVisualizationService._compute_velocity(historical)
    assert result["trend"] == "up"


def test_compute_velocity_down_trend():
    historical = [{"type": "daily", "views": max(300 - i * 7, 10)} for i in range(30)]
    result = PredictionVisualizationService._compute_velocity(historical)
    assert result["trend"] == "down"


def test_get_growth_velocity_sufficient(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.AnalyticsTimeService.get_daily_series") as mock_get,
    ):
        mock_get.return_value = {
            "points": [{"date": f"2026-01-{d:02d}", "views": 100 + i} for i, d in enumerate(range(1, 22))]
        }
        result = PredictionVisualizationService.get_growth_velocity(db, sample_user.id, days=21)
        assert "velocity" in result
        assert "trend" in result
        assert result["samples"] == 21


def test_get_growth_velocity_insufficient(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.AnalyticsTimeService.get_daily_series") as mock_get,
    ):
        mock_get.return_value = {"points": [{"date": "2026-01-01", "views": 100}]}
        result = PredictionVisualizationService.get_growth_velocity(db, sample_user.id, days=7)
        assert result["trend"] == "insufficient_data"


def _mock_timeline_deps(mock_query, mock_ee, mock_repo, videos):
    mock_query.return_value.join.return_value.filter.return_value.order_by.return_value.limit.return_value.all.return_value = videos
    mock_query.return_value.filter.return_value.first.return_value = MagicMock(views=0, likes=0)
    mock_ee.get_baseline_metrics.return_value = {}
    mock_ee.get_recent_performance_trend.return_value = {"trend": "stable", "change_pct": 0}
    mock_repo.get_by_creator_id.return_value = None


def _patch_video_user_id():
    return patch.object(Video, "user_id", create=True, new_callable=PropertyMock)


def test_get_intelligence_timeline_no_videos(db, sample_user):
    with (
        _patch_video_user_id(),
        patch("app.services.prediction_visualization_service.EvidenceEngineService") as mock_ee,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository") as mock_repo,
        patch.object(db, "query") as mock_query,
    ):
        _mock_timeline_deps(mock_query, mock_ee, mock_repo, [])
        result = PredictionVisualizationService.get_intelligence_timeline(db, sample_user.id)
        assert isinstance(result, list)


def test_get_intelligence_timeline_with_uploads(db, sample_user):
    with (
        _patch_video_user_id(),
        patch("app.services.prediction_visualization_service.EvidenceEngineService") as mock_ee,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository") as mock_repo,
        patch.object(db, "query") as mock_query,
    ):
        mock_video = MagicMock()
        mock_video.published_at = datetime.now(timezone.utc) - timedelta(days=5)
        mock_video.title = "Test Video"
        mock_video.id = 1

        mock_analytics = MagicMock()
        mock_analytics.views = 500
        mock_analytics.likes = 50
        mock_analytics.comments = 5
        mock_video.analytics = mock_analytics

        _mock_timeline_deps(mock_query, mock_ee, mock_repo, [mock_video])

        result = PredictionVisualizationService.get_intelligence_timeline(db, sample_user.id)
        assert len(result) >= 1
        upload_events = [e for e in result if e["type"] == "upload"]
        assert len(upload_events) >= 1
        assert upload_events[0]["title"] == "Test Video"


def test_get_intelligence_timeline_score_events(db, sample_user):
    with (
        _patch_video_user_id(),
        patch("app.services.prediction_visualization_service.EvidenceEngineService") as mock_ee,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository") as mock_repo,
        patch.object(db, "query") as mock_query,
    ):
        _mock_timeline_deps(mock_query, mock_ee, mock_repo, [])

        mock_scores = MagicMock()
        mock_scores.scores = {
            "momentum": {"score": 0.8, "momentum_pct": 15},
            "growth_risk": {"score": 0.5, "explanation": "Declining view velocity"},
            "content_decay_rate": {"score": 0.6, "explanation": "Content losing views"},
        }
        mock_repo.get_by_creator_id.return_value = mock_scores

        result = PredictionVisualizationService.get_intelligence_timeline(db, sample_user.id)
        types = [e["type"] for e in result]
        assert "opportunity" in types
        assert "risk" in types
        assert "warning" in types


def test_detect_score_events_momentum_only():
    scores = {"momentum": {"score": 0.8, "momentum_pct": 15}}
    events = PredictionVisualizationService._detect_score_events(scores)
    assert len(events) == 1
    assert events[0]["type"] == "opportunity"


def test_detect_score_events_low_scores():
    scores = {"momentum": {"score": 0.3}, "growth_risk": {"score": 0.2}, "content_decay_rate": {"score": 0.1}}
    events = PredictionVisualizationService._detect_score_events(scores)
    assert len(events) == 0


def test_simulate_scenario_insufficient_data(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
    ):
        mock_base.return_value = {"total_videos": 2, "avg_views": 100}
        result = PredictionVisualizationService.simulate_scenario(db, sample_user.id, "increase_frequency")
        assert result.get("error") == "insufficient_data"


def test_simulate_increase_frequency(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_scores,
        patch("app.services.prediction_visualization_service.ChannelRepository.get_all_by_user_id") as mock_channels,
    ):
        mock_base.return_value = {"total_videos": 10, "avg_views": 500}
        mock_scores_obj = MagicMock()
        mock_scores_obj.scores = {"momentum": {"score": 0.5}}
        mock_scores.return_value = mock_scores_obj
        mock_channels.return_value = [MagicMock(subscriber_count=100, view_count=10000)]

        result = PredictionVisualizationService.simulate_scenario(
            db, sample_user.id, "increase_frequency", {"target_vpw": 3.0, "current_vpw": 1.0}
        )
        assert "error" not in result
        assert result["scenario"] == "increase_frequency"
        assert "projected_monthly_views" in result["impacts"]
        assert "additional_views" in result["impacts"]
        assert len(result["tradeoffs"]) > 0


def test_simulate_improve_ctr(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_scores,
        patch("app.services.prediction_visualization_service.ChannelRepository.get_all_by_user_id") as mock_channels,
    ):
        mock_base.return_value = {"total_videos": 10, "avg_views": 1000}
        mock_scores_obj = MagicMock()
        mock_scores_obj.scores = {}
        mock_scores.return_value = mock_scores_obj
        mock_channels.return_value = []

        result = PredictionVisualizationService.simulate_scenario(
            db, sample_user.id, "improve_ctr", {"improvement_pct": 20}
        )
        assert result["scenario"] == "improve_ctr"
        assert result["impacts"]["current_avg_views"] == 1000
        assert result["impacts"]["projected_avg_views"] == 1200


def test_simulate_add_shorts(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_scores,
        patch("app.services.prediction_visualization_service.ChannelRepository.get_all_by_user_id") as mock_channels,
    ):
        mock_base.return_value = {"total_videos": 10, "avg_views": 2000}
        mock_scores_obj = MagicMock()
        mock_scores_obj.scores = {}
        mock_scores.return_value = mock_scores_obj
        mock_channels.return_value = []

        result = PredictionVisualizationService.simulate_scenario(
            db, sample_user.id, "add_shorts", {"shorts_per_week": 5, "existing_shorts": 1}
        )
        assert result["scenario"] == "add_shorts"
        assert result["impacts"]["estimated_monthly_shorts_views"] > 0
        assert len(result["tradeoffs"]) == 3


def test_simulate_improve_consistency(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_scores,
        patch("app.services.prediction_visualization_service.ChannelRepository.get_all_by_user_id") as mock_channels,
    ):
        mock_base.return_value = {"total_videos": 10, "avg_views": 800}
        mock_scores_obj = MagicMock()
        mock_scores_obj.scores = {}
        mock_scores.return_value = mock_scores_obj
        mock_channels.return_value = []

        result = PredictionVisualizationService.simulate_scenario(
            db, sample_user.id, "improve_consistency", {"current_gap_days": 14, "target_gap_days": 7}
        )
        assert result["scenario"] == "improve_consistency"
        assert result["impacts"]["uplift_pct"] > 0


def test_get_decision_score_history_no_scores(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_repo,
    ):
        mock_repo.return_value = None
        result = PredictionVisualizationService.get_decision_score_history(db, sample_user.id)
        assert result == []


def test_get_decision_score_history_with_scores(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_repo,
    ):
        mock_scores = MagicMock()
        mock_scores.scores = {
            "growth_momentum": {"score": 0.8, "explanation": "Strong growth"},
            "content_quality": {"score": 0.6, "explanation": "Good quality"},
            "engagement_rate": {"score": 0.7},
        }
        mock_repo.return_value = mock_scores
        result = PredictionVisualizationService.get_decision_score_history(db, sample_user.id)
        assert len(result) == 3
        assert result[0]["score"] >= result[1]["score"]
        names = [r["name"] for r in result]
        assert "Growth Momentum" in names
        assert "Content Quality" in names


def test_get_decision_score_history_flat_values(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_repo,
    ):
        mock_scores = MagicMock()
        mock_scores.scores = {
            "growth_rate": 0.75,
            "consistency": 0.6,
            "momentum": {"score": 0.9, "explanation": "Accelerating"},
        }
        mock_repo.return_value = mock_scores
        result = PredictionVisualizationService.get_decision_score_history(db, sample_user.id)
        assert len(result) == 3


def test_get_topic_performance_trends_no_data(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_repo,
    ):
        mock_repo.return_value = None
        assert PredictionVisualizationService.get_topic_performance_trends(db, sample_user.id) == []


def test_get_topic_performance_trends_with_topics(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_repo,
    ):
        mock_scores = MagicMock()
        mock_scores.scores = {
            "topic_opportunity": {
                "top_opportunities": [
                    {"topic": "Python", "score": 0.9, "avg_views": 5000, "vs_average": 1.5, "video_count": 10},
                    {"topic": "Data Science", "score": 0.7, "avg_views": 3000, "vs_average": 1.2, "video_count": 5},
                ]
            }
        }
        mock_repo.return_value = mock_scores
        result = PredictionVisualizationService.get_topic_performance_trends(db, sample_user.id)
        assert len(result) == 2
        assert result[0]["topic"] == "Python"
        assert result[0]["vs_average"] == 1.5


def test_simulate_change_upload_day(db, sample_user):
    with (
        patch("app.services.prediction_visualization_service.EvidenceEngineService.get_baseline_metrics") as mock_base,
        patch("app.services.prediction_visualization_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_scores,
        patch("app.services.prediction_visualization_service.ChannelRepository.get_all_by_user_id") as mock_channels,
    ):
        mock_base.return_value = {"total_videos": 10, "avg_views": 500}
        mock_scores_obj = MagicMock()
        mock_scores_obj.scores = {
            "publishing_time": {
                "best_day": "Saturday",
                "day_performance": {"Monday": 400, "Wednesday": 450, "Saturday": 600},
            }
        }
        mock_scores.return_value = mock_scores_obj
        mock_channels.return_value = []

        result = PredictionVisualizationService.simulate_scenario(db, sample_user.id, "change_upload_day")
        assert result["scenario"] == "change_upload_day"
        assert result["impacts"]["best_day"] == "Saturday"
        assert result["impacts"]["uplift_pct"] > 0
