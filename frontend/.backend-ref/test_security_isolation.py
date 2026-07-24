"""Verify user data isolation - no user can access another user's data."""

from datetime import datetime, timezone

from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository
from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.creator_analysis_run_repository import CreatorAnalysisRunRepository
from app.repositories.background_job_repository import BackgroundJobRepository
from app.services.dashboard_service import DashboardService
from app.services.growth_service import GrowthService


def _create_user_channel_data(db, user_id, label="user"):
    channel = Channel(
        youtube_channel_id=f"{label}_ch", title=f"{label}_channel", description="",
        subscriber_count=100, video_count=5, view_count=5000,
        user_id=user_id,
    )
    db.add(channel)
    db.flush()

    video1 = Video(
        youtube_video_id=f"{label}_v1", title=f"{label}_video_1",
        description="", published_at=datetime.now(timezone.utc),
        channel_id=channel.id,
    )
    video2 = Video(
        youtube_video_id=f"{label}_v2", title=f"{label}_video_2",
        description="", published_at=datetime.now(timezone.utc),
        channel_id=channel.id,
    )
    db.add(video1)
    db.add(video2)
    db.flush()

    db.add(VideoAnalytics(video_id=video1.id, views=100, likes=10, comments=1))
    db.add(VideoAnalytics(video_id=video2.id, views=200, likes=20, comments=2))
    db.flush()

    return channel, [video1, video2]


def test_video_isolation(db, sample_user):
    """User 9999 should not see sample_user's videos via VideoRepository."""
    _create_user_channel_data(db, sample_user.id)
    db.flush()

    videos_9999 = VideoRepository.get_by_channel_id(db, 9999)
    assert len(videos_9999) == 0

    # Videos should be retrievable by actual channel
    channel = ChannelRepository.get_by_user_id(db, sample_user.id)
    assert channel is not None

    videos = VideoRepository.get_by_channel_id(db, channel.id)
    assert len(videos) == 2


def test_dashboard_growth_isolation(db, sample_user):
    _create_user_channel_data(db, sample_user.id)
    db.flush()

    other_result = DashboardService.get_growth(db, 9999)
    assert other_result["items"] == []

    growth_other = GrowthService.get_growth(db, 9999)
    assert growth_other["views_growth"] == 0.0


def test_insight_isolation(db, sample_user):
    AIInsightRepository.create(
        db, user_id=sample_user.id,
        insight_type="performance", title="T", description="D",
    )
    db.flush()

    other_insights = AIInsightRepository.get_by_user_id(db, 9999)
    assert len(other_insights) == 0


def test_recommendation_isolation(db, sample_user):
    RecommendationRepository.create(
        db, user_id=sample_user.id,
        recommendation_type="content", content="C",
    )
    db.flush()

    other_recs = RecommendationRepository.get_by_user_id(db, 9999)
    assert len(other_recs) == 0


def test_creator_features_isolation(db, sample_user):
    CreatorFeaturesRepository.create(
        db, user_id=sample_user.id, niche="tech",
    )
    db.flush()

    other_features = CreatorFeaturesRepository.get_by_user_id(db, 9999)
    assert other_features is None


def test_analysis_run_isolation(db, sample_user):
    CreatorAnalysisRunRepository.create(
        db, user_id=sample_user.id,
        provider="llm", model="test",
    )
    db.flush()

    other_runs = CreatorAnalysisRunRepository.get_by_user_id(db, 9999)
    assert len(other_runs) == 0


def test_background_job_isolation(db, sample_user):
    BackgroundJobRepository.create(
        db, user_id=sample_user.id, job_type="youtube_sync",
    )
    db.flush()

    other_jobs = BackgroundJobRepository.get_by_user_id(db, 9999)
    assert len(other_jobs) == 0


def test_dashboard_overview_isolation(db, sample_user):
    _create_user_channel_data(db, sample_user.id)
    db.flush()

    other_data = DashboardService.get_dashboard(db, 9999)
    assert "message" in other_data


def test_video_isolation_across_users(db, sample_user):
    """
    Even if one user creates data with a channel_id corresponding to another user,
    the videos endpoint should not leak data.
    """
    _create_user_channel_data(db, sample_user.id)
    db.flush()

    videos_data = DashboardService.get_videos(db, 9999)
    assert videos_data["items"] == []
