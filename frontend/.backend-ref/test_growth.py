from datetime import datetime, timedelta, timezone

from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.services.growth_service import GrowthService


def test_growth_positive_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="gc1", title="GC1", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="gv1", title="GV1", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=30),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    # Previous period snapshot (older)
    old_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=100, likes=10, comments=1,
        fetched_at=now - timedelta(days=14),
    )
    # Current period snapshot
    new_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=200, likes=20, comments=2,
        fetched_at=now - timedelta(days=1),
    )
    db.add(old_snap)
    db.add(new_snap)
    db.flush()

    result = GrowthService.get_growth(db, sample_user.id, days=7)

    assert result["views_growth"] > 0
    assert result["likes_growth"] > 0
    assert result["comments_growth"] > 0
    assert result["trend_direction"] in ("up", "stable")


def test_growth_negative_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="gc2", title="GC2", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="gv2", title="GV2", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=30),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    old_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=200, likes=20, comments=2,
        fetched_at=now - timedelta(days=14),
    )
    new_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=100, likes=10, comments=1,
        fetched_at=now - timedelta(days=1),
    )
    db.add(old_snap)
    db.add(new_snap)
    db.flush()

    result = GrowthService.get_growth(db, sample_user.id, days=7)

    assert result["views_growth"] < 0
    assert result["likes_growth"] < 0
    assert result["comments_growth"] < 0


def test_growth_zero_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="gc3", title="GC3", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="gv3", title="GV3", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=30),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=100, likes=10, comments=1,
        fetched_at=now - timedelta(days=1),
    )
    db.add(snap)
    db.flush()

    result = GrowthService.get_growth(db, sample_user.id, days=7)

    assert isinstance(result["views_growth"], float)
    assert isinstance(result["likes_growth"], float)
    assert isinstance(result["comments_growth"], float)
    assert isinstance(result["uploads_growth"], float)


def test_growth_no_channel(db, sample_user):
    result = GrowthService.get_growth(db, sample_user.id, days=7)
    assert result["views_growth"] == 0.0
    assert result["trend_direction"] == "stable"


def test_growth_user_isolation(db, sample_user):
    other_user_id = 9999

    result = GrowthService.get_growth(db, other_user_id, days=7)
    assert result["views_growth"] == 0.0
