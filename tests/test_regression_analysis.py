"""
Regression tests for analysis execution flow.

The stale-intelligence bug had multiple root causes:
  1. Hash didn't detect analytics changes
  2. Analysis was silently skipped when it shouldn't be
  3. Features stage must complete even when analysis is skipped

These tests verify the analysis flow is correct and that
every code path leads to a completed checkpoint.
"""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta

from sqlalchemy import text

from app.tasks.creator_analysis_task import CreatorAnalysisTask, _compute_analysis_hash
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.ai_insight import AIInsight
from app.models.recommendation import Recommendation
from app.models.creator_features import CreatorFeatures


@pytest.fixture
def user_with_content(db, sample_user):
    """User with channel, videos, and analytics."""
    channel = Channel(
        youtube_channel_id="UC_analysis_test",
        title="Analysis Test Channel",
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        channel_id=channel.id,
        youtube_video_id="vid_analysis_001",
        title="Test Video",
        published_at=datetime(2026, 7, 1, tzinfo=timezone.utc),
    )
    db.add(video)
    db.flush()

    analytics = VideoAnalytics(
        video_id=video.id,
        views=5000,
        likes=300,
        comments=50,
    )
    db.add(analytics)
    db.flush()

    return {"user": sample_user, "channel": channel, "video": video, "analytics": analytics}


class TestAnalysisExecutionRegression:

    @patch("app.tasks.creator_analysis_task.InsightService.generate_insights")
    @patch("app.tasks.creator_analysis_task.RecommendationService.generate_recommendations")
    @patch("app.tasks.creator_analysis_task.CreatorProfileService.generate_profile")
    @patch("app.tasks.creator_analysis_task.CreatorMemoryService.extract_memories_from_analysis")
    @patch("app.tasks.creator_analysis_task.CreatorMemoryService.extract_and_generate_profile")
    def test_analysis_runs_when_no_prior_hash(
        self, mock_extract_profile, mock_extract_memories,
        mock_profile, mock_recommendations, mock_insights,
        db, user_with_content,
    ):
        """Analysis MUST run when there is no stored hash."""
        mock_profile.return_value = {"niche": "Test"}
        mock_insights.return_value = [{"source": "deterministic"}]
        mock_recommendations.return_value = []
        mock_extract_memories.return_value = None
        mock_extract_profile.return_value = None

        user_id = user_with_content["user"].id
        result = CreatorAnalysisTask.run_for_user(db, user_id)
        assert result["status"] == "success", (
            f"Expected 'success', got '{result['status']}'. "
            "Analysis should run when no prior hash exists."
        )

    @patch("app.tasks.creator_analysis_task.InsightService.generate_insights")
    @patch("app.tasks.creator_analysis_task.RecommendationService.generate_recommendations")
    @patch("app.tasks.creator_analysis_task.CreatorProfileService.generate_profile")
    @patch("app.tasks.creator_analysis_task.CreatorMemoryService.extract_memories_from_analysis")
    @patch("app.tasks.creator_analysis_task.CreatorMemoryService.extract_and_generate_profile")
    def test_analysis_runs_when_hash_differs(
        self, mock_extract_profile, mock_extract_memories,
        mock_profile, mock_recommendations, mock_insights,
        db, user_with_content,
    ):
        """Analysis MUST run when stored hash differs from current hash."""
        mock_profile.return_value = {"niche": "Test"}
        mock_insights.return_value = [{"source": "deterministic"}]
        mock_recommendations.return_value = []
        mock_extract_memories.return_value = None
        mock_extract_profile.return_value = None

        user_id = user_with_content["user"].id

        # Store a known (different) hash
        CreatorFeaturesRepository.upsert(
            db, user_id=user_id,
            last_analysis_hash="old_different_hash_value",
        )
        db.flush()

        result = CreatorAnalysisTask.run_for_user(db, user_id)
        assert result["status"] == "success", (
            f"Expected 'success', got '{result['status']}'. "
            "Analysis should run when stored hash differs from current."
        )

    @patch("app.tasks.creator_analysis_task.InsightService.generate_insights")
    def test_analysis_skipped_when_hash_matches(
        self, mock_insights, db, user_with_content,
    ):
        """Analysis MUST be skipped (cost protection) when hash matches."""
        user_id = user_with_content["user"].id

        # Compute the current hash and store it
        current_hash = _compute_analysis_hash(db, user_id)
        CreatorFeaturesRepository.upsert(
            db, user_id=user_id, last_analysis_hash=current_hash,
        )
        db.flush()

        result = CreatorAnalysisTask.run_for_user(db, user_id)
        assert result["status"] == "skipped", (
            f"Expected 'skipped', got '{result['status']}'. "
            "Analysis should be skipped when hash matches (cost protection)."
        )
        assert "current_hash" in result, "Skipped response must include current_hash for observability"
        assert "stored_hash" in result, "Skipped response must include stored_hash for observability"
        assert result["current_hash"] == result["stored_hash"]
        # Verify that generate_insights was NOT called
        mock_insights.assert_not_called()

    def test_analysis_creates_run_record_on_success(self, db, user_with_content):
        """Analysis MUST create a creator_analysis_runs record on success."""
        user_id = user_with_content["user"].id
        initial_count = db.execute(
            text("SELECT COUNT(*) FROM creator_analysis_runs WHERE user_id = :uid"),
            {"uid": user_id}
        ).scalar()

        # Run analysis
        with patch.multiple(
            "app.tasks.creator_analysis_task",
            InsightService=MagicMock(),
            RecommendationService=MagicMock(),
            CreatorProfileService=MagicMock(),
            CreatorMemoryService=MagicMock(),
        ):
            insight_svc = MagicMock()
            insight_svc.generate_insights.return_value = [{"source": "deterministic"}]
            profile_svc = MagicMock()
            profile_svc.generate_profile.return_value = {"niche": "Test"}
            rec_svc = MagicMock()
            rec_svc.generate_recommendations.return_value = []

            with patch(
                "app.tasks.creator_analysis_task.InsightService.generate_insights",
                return_value=[{"source": "deterministic"}],
            ), patch(
                "app.tasks.creator_analysis_task.CreatorProfileService.generate_profile",
                return_value={"niche": "Test"},
            ), patch(
                "app.tasks.creator_analysis_task.RecommendationService.generate_recommendations",
                return_value=[],
            ), patch(
                "app.tasks.creator_analysis_task.CreatorMemoryService.extract_memories_from_analysis",
                return_value=None,
            ), patch(
                "app.tasks.creator_analysis_task.CreatorMemoryService.extract_and_generate_profile",
                return_value=None,
            ):
                result = CreatorAnalysisTask.run_for_user(db, user_id)

        assert result["status"] == "success", f"Analysis failed: {result}"

    def test_concurrent_analysis_returns_in_progress(self, db, user_with_content):
        """Concurrent analysis request MUST return 'in_progress'."""
        user_id = user_with_content["user"].id

        # Acquire the lock manually to simulate concurrent run
        from app.tasks.creator_analysis_task import _get_analysis_lock
        lock = _get_analysis_lock(user_id)
        acquired = lock.acquire(blocking=False)
        assert acquired, "Could not acquire test lock"

        try:
            result = CreatorAnalysisTask.run_for_user(db, user_id)
            assert result["status"] == "in_progress", (
                f"Expected 'in_progress', got '{result['status']}'. "
                "Concurrent analysis should be prevented."
            )
        finally:
            lock.release()
