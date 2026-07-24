from datetime import datetime

import pytest
from sqlalchemy.orm import Session

from app.models.ai_insight import AIInsight
from app.models.channel import Channel
from app.models.creator_analysis_run import CreatorAnalysisRun
from app.models.creator_score import CreatorScore
from app.models.recommendation import Recommendation
from app.models.recommendation_feedback import RecommendationFeedback
from app.models.user import User
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.repositories.channel_repository import ChannelRepository
from app.repositories.recommendation_repository import RecommendationRepository


def _setup_full_user_graph(db: Session, user: User) -> dict:
    channel = ChannelRepository.create(
        db, youtube_channel_id="cascade_test_channel", title="Cascade Test",
        description=None, thumbnail_url=None,
        subscriber_count=100, video_count=5, view_count=500,
        user_id=user.id,
    )

    video = Video(
        youtube_video_id="cascade_video_1", title="Cascade Video",
        published_at=datetime(2025, 1, 1), channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    analytics = VideoAnalytics(views=100, likes=10, comments=5, video_id=video.id)
    db.add(analytics)
    db.flush()

    snapshot = VideoAnalyticsSnapshot(
        video_id=video.id, views=50, likes=5, comments=2,
        fetched_at=datetime(2025, 6, 1),
    )
    db.add(snapshot)
    db.flush()

    score = CreatorScore(
        user_id=user.id, score=0.8,
        consistency_score=0.7, growth_score=0.6,
        engagement_score=0.9, performance_score=0.5,
        content_intelligence_score=0.4,
    )
    db.add(score)
    db.flush()

    insight = AIInsight(
        user_id=user.id, type="performance", title="Test Insight",
        description="Test description", priority="high",
    )
    db.add(insight)
    db.flush()

    rec = RecommendationRepository.create(
        db, user_id=user.id, recommendation_type="content", content="Test rec",
    )

    analysis = CreatorAnalysisRun(
        user_id=user.id, provider="test", model="test",
    )
    db.add(analysis)
    db.flush()

    rec_feedback = RecommendationFeedback(
        recommendation_id=rec.id, user_id=user.id,
        feedback_type="like",
    )
    db.add(rec_feedback)
    db.flush()

    return {
        "channel": channel,
        "video": video,
        "analytics": analytics,
        "snapshot": snapshot,
        "score": score,
        "insight": insight,
        "rec": rec,
        "rec_feedback": rec_feedback,
        "analysis": analysis,
    }


def test_user_deletion_cascades_to_channels(db, sample_user):
    _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    channels = db.query(Channel).filter(Channel.user_id == sample_user.id).all()
    assert len(channels) == 0


def test_user_deletion_cascades_to_videos(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    videos = db.query(Video).filter(Video.id == objs["video"].id).all()
    assert len(videos) == 0


def test_user_deletion_cascades_to_analytics(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    analytics = db.query(VideoAnalytics).filter(VideoAnalytics.id == objs["analytics"].id).all()
    assert len(analytics) == 0


def test_user_deletion_cascades_to_snapshots(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    snapshots = db.query(VideoAnalyticsSnapshot).filter(VideoAnalyticsSnapshot.id == objs["snapshot"].id).all()
    assert len(snapshots) == 0


def test_user_deletion_cascades_to_creator_score(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    scores = db.query(CreatorScore).filter(CreatorScore.id == objs["score"].id).all()
    assert len(scores) == 0


def test_user_deletion_cascades_to_insights(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    insights = db.query(AIInsight).filter(AIInsight.id == objs["insight"].id).all()
    assert len(insights) == 0


def test_user_deletion_cascades_to_recommendations(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    recs = db.query(Recommendation).filter(Recommendation.id == objs["rec"].id).all()
    assert len(recs) == 0


def test_user_deletion_cascades_to_analysis_runs(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    runs = db.query(CreatorAnalysisRun).filter(CreatorAnalysisRun.id == objs["analysis"].id).all()
    assert len(runs) == 0


def test_user_deletion_cascades_to_recommendation_feedback(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(sample_user)
    db.flush()

    feedbacks = db.query(RecommendationFeedback).filter(RecommendationFeedback.id == objs["rec_feedback"].id).all()
    assert len(feedbacks) == 0


def test_user_deletion_no_integrity_error(db, sample_user):
    _setup_full_user_graph(db, sample_user)
    db.flush()

    try:
        db.delete(sample_user)
        db.flush()
    except Exception as e:
        pytest.fail(f"User deletion raised unexpected exception: {e}")


def test_channel_deletion_cascades_to_videos(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(objs["channel"])
    db.flush()

    videos = db.query(Video).filter(Video.id == objs["video"].id).all()
    assert len(videos) == 0


def test_video_deletion_cascades_to_analytics(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(objs["video"])
    db.flush()

    analytics = db.query(VideoAnalytics).filter(VideoAnalytics.id == objs["analytics"].id).all()
    assert len(analytics) == 0


def test_video_deletion_cascades_to_snapshots(db, sample_user):
    objs = _setup_full_user_graph(db, sample_user)
    db.flush()

    db.delete(objs["video"])
    db.flush()

    snapshots = db.query(VideoAnalyticsSnapshot).filter(VideoAnalyticsSnapshot.id == objs["snapshot"].id).all()
    assert len(snapshots) == 0
