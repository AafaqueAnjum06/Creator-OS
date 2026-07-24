"""
Regression tests for the analysis hash algorithm.

The hash algorithm was previously too coarse — it only checked:
  - latest video published_at
  - video count
  - max views

This meant analytics-only changes (non-max views, likes, comments)
never triggered re-analysis. The fix added aggregate analytics
(total_views, total_likes, total_comments) to the hash input.

If a future refactor reverts to the old algorithm,
these tests MUST fail.
"""
import hashlib

import pytest
from datetime import datetime, timezone
from sqlalchemy import func

from app.tasks.creator_analysis_task import _compute_analysis_hash
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics


def _old_hash_algorithm(db, user_id):
    """
    Simulates the OLD (broken) hash algorithm.
    Used to prove the test would pass with old code.
    """
    raw = []
    latest_video = (
        db.query(Video.published_at)
        .filter(Video.channel_id.in_(
            db.query(Channel.id).filter(Channel.user_id == user_id)
        ))
        .order_by(Video.published_at.desc())
        .first()
    )
    if latest_video:
        raw.append(str(latest_video[0].timestamp()))
    video_count = (
        db.query(Video.id)
        .filter(Video.channel_id.in_(
            db.query(Channel.id).filter(Channel.user_id == user_id)
        ))
        .count()
    )
    raw.append(str(video_count))
    analytics_ids = [
        r[0] for r in db.query(Video.id)
        .filter(Video.channel_id.in_(
            db.query(Channel.id).filter(Channel.user_id == user_id)
        ))
        .all()
    ]
    if analytics_ids:
        latest_analytics = (
            db.query(VideoAnalytics.views)
            .filter(VideoAnalytics.video_id.in_(analytics_ids))
            .order_by(VideoAnalytics.views.desc())
            .first()
        )
        if latest_analytics:
            raw.append(str(latest_analytics[0]))
    hash_input = "|".join(raw)
    return hashlib.sha256(hash_input.encode()).hexdigest()


@pytest.fixture
def user_with_videos(db, sample_user):
    """Create a user with 1 channel, 2 videos, and analytics."""
    channel = Channel(
        youtube_channel_id="UC_hash_test",
        title="Hash Test Channel",
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video1 = Video(
        channel_id=channel.id,
        youtube_video_id="vid_hash_001",
        title="Test Video 1",
        published_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
    )
    video2 = Video(
        channel_id=channel.id,
        youtube_video_id="vid_hash_002",
        title="Test Video 2",
        published_at=datetime(2026, 6, 15, tzinfo=timezone.utc),
    )
    db.add(video1)
    db.add(video2)
    db.flush()

    analytics1 = VideoAnalytics(
        video_id=video1.id,
        views=1000,
        likes=50,
        comments=10,
    )
    analytics2 = VideoAnalytics(
        video_id=video2.id,
        views=500,
        likes=25,
        comments=5,
    )
    db.add(analytics1)
    db.add(analytics2)
    db.flush()

    return {
        "user": sample_user,
        "channel": channel,
        "videos": [video1, video2],
        "analytics": [analytics1, analytics2],
    }


class TestAnalysisHashRegression:

    def test_hash_detects_views_change(self, db, user_with_videos):
        """Hash MUST change when a single video's views change."""
        user_id = user_with_videos["user"].id
        hash_before = _compute_analysis_hash(db, user_id)

        # Modify views on the first video
        analytics = user_with_videos["analytics"][0]
        analytics.views = 1001
        db.flush()

        hash_after = _compute_analysis_hash(db, user_id)
        assert hash_before != hash_after, (
            "Hash did not change after views modification. "
            "The hash algorithm likely excludes aggregate analytics."
        )

    def test_hash_detects_likes_change(self, db, user_with_videos):
        """Hash MUST change when likes change (even if views are unchanged)."""
        user_id = user_with_videos["user"].id
        hash_before = _compute_analysis_hash(db, user_id)

        analytics = user_with_videos["analytics"][0]
        analytics.likes = 51
        db.flush()

        hash_after = _compute_analysis_hash(db, user_id)
        assert hash_before != hash_after, (
            "Hash did not change after likes modification. "
            "The hash algorithm likely excludes likes from aggregate."
        )

    def test_hash_detects_comments_change(self, db, user_with_videos):
        """Hash MUST change when comments change."""
        user_id = user_with_videos["user"].id
        hash_before = _compute_analysis_hash(db, user_id)

        analytics = user_with_videos["analytics"][0]
        analytics.comments = 11
        db.flush()

        hash_after = _compute_analysis_hash(db, user_id)
        assert hash_before != hash_after, (
            "Hash did not change after comments modification. "
            "The hash algorithm likely excludes comments from aggregate."
        )

    def test_old_hash_misses_views_change(self, db, user_with_videos):
        """
        Prove the OLD hash algorithm would NOT detect a views-only change
        on a non-max-views video (MAX is from video 1 at 1000).
        This confirms the regression test is meaningful.
        """
        user_id = user_with_videos["user"].id
        hash_before = _old_hash_algorithm(db, user_id)

        # Change the SECOND video (views=500 -> 501) — MAX stays 1000
        analytics = user_with_videos["analytics"][1]
        analytics.views = 501
        db.flush()

        hash_after = _old_hash_algorithm(db, user_id)
        assert hash_before == hash_after, (
            "The OLD hash algorithm unexpectedly changed. "
            "This test setup may be flawed."
        )

    def test_new_hash_catches_what_old_missed(self, db, user_with_videos):
        """
        Verify the NEW hash catches the exact change the OLD hash missed
        (non-max-views video change).
        """
        user_id = user_with_videos["user"].id
        analytics = user_with_videos["analytics"][1]  # non-max video

        old_before = _old_hash_algorithm(db, user_id)
        new_before = _compute_analysis_hash(db, user_id)

        analytics.views = 501  # was 500
        db.flush()

        old_after = _old_hash_algorithm(db, user_id)
        new_after = _compute_analysis_hash(db, user_id)

        # Old algorithm MUST NOT detect this change (MAX views unchanged)
        assert old_before == old_after, "Old algorithm detected change (unexpected)"
        # New algorithm MUST detect this change
        assert new_before != new_after, "New algorithm did NOT detect change (REGRESSION)"

    def test_hash_stable_for_identical_data(self, db, user_with_videos):
        """Same data MUST produce the same hash."""
        user_id = user_with_videos["user"].id
        hash1 = _compute_analysis_hash(db, user_id)
        # Recompute without any change
        db.flush()
        hash2 = _compute_analysis_hash(db, user_id)
        assert hash1 == hash2, "Hash changed for identical data (stability regression)"

    def test_hash_includes_total_views(self, db, user_with_videos):
        """Hash must include total_views (proven by content, not just inference)."""
        user_id = user_with_videos["user"].id
        hash_with_2_videos = _compute_analysis_hash(db, user_id)

        # Remove one video (and its analytics) — total views changes
        video_to_remove = user_with_videos["videos"][1]
        analytics_to_remove = user_with_videos["analytics"][1]
        db.delete(analytics_to_remove)
        db.delete(video_to_remove)
        db.flush()

        hash_with_1_video = _compute_analysis_hash(db, user_id)
        assert hash_with_2_videos != hash_with_1_video, (
            "Hash unchanged after video removal. "
            "Total views must be part of hash input."
        )

    def test_hash_differs_from_old_algorithm(self, db, user_with_videos):
        """The new hash MUST differ from the old algorithm's output."""
        user_id = user_with_videos["user"].id
        old_hash = _old_hash_algorithm(db, user_id)
        new_hash = _compute_analysis_hash(db, user_id)
        # Only relevant when both algorithms would have different inputs
        # (they will differ because new includes aggregates)
        assert old_hash != new_hash, (
            "New hash matches old hash. "
            "The new algorithm likely doesn't include aggregate analytics."
        )

    def test_empty_user_returns_empty_hash(self, db, sample_user):
        """User with no channels/videos should return empty hash."""
        hash_val = _compute_analysis_hash(db, sample_user.id)
        assert hash_val == "", "Empty user should produce empty hash"

    def test_features_stage_skipped_when_hash_matches(self, db, sample_user):
        """Integration test: features stage skips when analysis hash matches."""
        from unittest.mock import patch, MagicMock
        from app.repositories.creator_features_repository import CreatorFeaturesRepository
        from app.tasks.creator_analysis_task import CreatorAnalysisTask

        channel = Channel(
            youtube_channel_id="UC_pipeline_hash_test",
            title="Pipeline Hash Test",
            user_id=sample_user.id,
        )
        db.add(channel)
        db.flush()

        video = Video(
            channel_id=channel.id,
            youtube_video_id="vid_pipeline_hash_001",
            title="Pipeline Hash Video",
            published_at=datetime(2026, 7, 1, tzinfo=timezone.utc),
        )
        db.add(video)
        db.flush()

        analytics = VideoAnalytics(video_id=video.id, views=5000, likes=300, comments=50)
        db.add(analytics)
        db.flush()

        current_hash = _compute_analysis_hash(db, sample_user.id)
        CreatorFeaturesRepository.upsert(
            db, user_id=sample_user.id, last_analysis_hash=current_hash,
        )
        db.flush()
        db.commit()

        with patch.multiple(
            "app.tasks.creator_analysis_task",
            InsightService=MagicMock(),
            RecommendationService=MagicMock(),
            CreatorProfileService=MagicMock(),
            CreatorMemoryService=MagicMock(),
        ):
            result = CreatorAnalysisTask.run_for_user(db, sample_user.id)
            assert result["status"] == "skipped"
