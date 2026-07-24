"""Tests for the new event-driven pipeline orchestrator and priority service."""
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta, timezone

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.services.priority_service import (
    compute_importance_score,
    rank_videos_by_sql,
)


class TestPriorityService:

    def test_compute_importance_score_basic(self):
        score = compute_importance_score(views=1000, likes=100, comments=50)
        assert score > 0
        assert isinstance(score, float)

    def test_compute_importance_score_high_engagement_boosts(self):
        low = compute_importance_score(views=1000, likes=10, comments=5)
        high = compute_importance_score(views=1000, likes=500, comments=200)
        assert high > low, "High engagement should score higher"

    def test_compute_importance_score_recent_videos_boosted(self):
        old = compute_importance_score(
            views=1000, likes=100, comments=50,
            days_since_published=365,
        )
        recent = compute_importance_score(
            views=1000, likes=100, comments=50,
            days_since_published=1,
            is_recent=True,
        )
        assert recent > old, "Recent videos should score higher"

    def test_compute_importance_score_missing_intelligence_boosted(self):
        with_intel = compute_importance_score(
            views=1000, likes=100, comments=50,
            missing_intelligence=False,
        )
        without_intel = compute_importance_score(
            views=1000, likes=100, comments=50,
            missing_intelligence=True,
        )
        assert without_intel > with_intel, "Missing intelligence should boost score"

    def test_compute_importance_score_failed_before_penalized(self):
        no_fail = compute_importance_score(
            views=1000, likes=100, comments=50,
            failed_before=False,
        )
        failed = compute_importance_score(
            views=1000, likes=100, comments=50,
            failed_before=True,
        )
        assert no_fail >= failed, "Failed before should penalize (or at least not boost)"

    def test_compute_importance_score_creator_selected_maximum(self):
        normal = compute_importance_score(views=100, likes=10, comments=5)
        selected = compute_importance_score(
            views=100, likes=10, comments=5,
            creator_selected=True,
        )
        assert selected > normal + 5, "Creator selected should add significant bonus"

    def test_rank_videos_by_sql_returns_ordered_ids(self, db, sample_user):
        channel = Channel(
            youtube_channel_id="UC_priority_test",
            title="Priority Test",
            user_id=sample_user.id,
            is_demo=True,
        )
        db.add(channel)
        db.flush()
        db.refresh(channel)

        old_video = Video(
            youtube_video_id="old_vid",
            channel_id=channel.id,
            title="Old Video",
            published_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=200),
        )
        db.add(old_video)
        db.flush()

        recent_video = Video(
            youtube_video_id="recent_vid",
            channel_id=channel.id,
            title="Recent Video",
            published_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=1),
        )
        db.add(recent_video)
        db.flush()
        db.refresh(recent_video)

        VideoAnalytics(
            video_id=recent_video.id,
            views=50000,
            likes=5000,
            comments=1000,
        )
        db.flush()
        db.commit()

        ranked = rank_videos_by_sql(db, channel.id, limit=10)
        assert len(ranked) > 0
        assert ranked[0] == recent_video.id, "Recent high-engagement video should be first"
