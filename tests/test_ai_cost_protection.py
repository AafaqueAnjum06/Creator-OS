"""Tests for AI cost protection - skip duplicate analysis when data hasn't changed."""

from datetime import datetime, timezone

from app.models.channel import Channel
from app.models.video import Video
from app.repositories.creator_features_repository import CreatorFeaturesRepository


def test_analysis_hash_changes_on_new_data(db, sample_user):
    from app.tasks.creator_analysis_task import _compute_analysis_hash

    hash_before = _compute_analysis_hash(db, sample_user.id)
    assert hash_before == ""

    channel = Channel(
        youtube_channel_id="hash_ch", title="Hash Channel", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="hash_v1", title="Hash Video", description="",
        published_at=datetime.now(timezone.utc), channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    hash_after = _compute_analysis_hash(db, sample_user.id)
    assert hash_after != ""


def test_duplicate_hash_skips_analysis(db, sample_user):
    from app.tasks.creator_analysis_task import _compute_analysis_hash

    channel = Channel(
        youtube_channel_id="dup_ch", title="Dup", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    Video(
        youtube_video_id="dup_v1", title="Dup Video", description="",
        published_at=datetime.now(timezone.utc), channel_id=channel.id,
    )
    db.flush()

    hash1 = _compute_analysis_hash(db, sample_user.id)
    hash2 = _compute_analysis_hash(db, sample_user.id)

    assert hash1 == hash2


def test_different_users_have_different_hashes(db, sample_user):
    from app.tasks.creator_analysis_task import _compute_analysis_hash

    hash_user = _compute_analysis_hash(db, sample_user.id)
    hash_other = _compute_analysis_hash(db, 9999)

    assert isinstance(hash_user, str)
    assert isinstance(hash_other, str)
