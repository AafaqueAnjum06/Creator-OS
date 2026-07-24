from datetime import datetime, timedelta, timezone

from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.services.growth_intelligence_service import GrowthIntelligenceService


def test_growth_intelligence_accelerating(db, sample_user):
    channel = Channel(
        youtube_channel_id="gi1", title="GI1", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv1", title="GIV1", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=100, likes=10, comments=1, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=300, likes=30, comments=5, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] in ("accelerating", "growing")
    assert result["confidence"] > 0.5
    assert result["growth_explanation"]


def test_growth_intelligence_insufficient_data(db, sample_user):
    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)
    assert result["growth_status"] == "insufficient_data"
    assert result["confidence"] == 0.2


def test_growth_intelligence_returns_raw_fields(db, sample_user):
    channel = Channel(
        youtube_channel_id="gi2", title="GI2", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv2", title="GIV2", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=50, likes=5, comments=0, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=50, likes=5, comments=0, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert "views_growth" in result
    assert "likes_growth" in result
    assert "trend_direction" in result
    assert "current_period" in result
    assert "previous_period" in result
    assert result["growth_status"] == "stable"


def test_growth_intelligence_declining(db, sample_user):
    channel = Channel(
        youtube_channel_id="gi3", title="GI3", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv3", title="GIV3", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=500, likes=50, comments=10, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=200, likes=20, comments=5, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] == "declining"
    assert result["confidence"] >= 0.5


def test_growth_intelligence_tiny_change_returns_stable(db, sample_user):
    """+0.1% views change should be classified as stable, not growing."""
    channel = Channel(
        youtube_channel_id="gi_tiny", title="GITiny", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv_tiny", title="GIVTiny", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=1000, likes=10, comments=1, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=1001, likes=10, comments=1, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] == "stable"


def test_growth_intelligence_meaningful_increase_returns_growing(db, sample_user):
    """~4% views increase should be classified as growing."""
    channel = Channel(
        youtube_channel_id="gi_grow", title="GIGrow", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv_grow", title="GIVGrow", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=100, likes=10, comments=1, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=104, likes=10, comments=1, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] == "growing"


def test_growth_intelligence_meaningful_decrease_returns_declining(db, sample_user):
    """~-4% views decrease should be classified as declining."""
    channel = Channel(
        youtube_channel_id="gi_dec", title="GIDec", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="giv_dec", title="GIVDec", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=60),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=100, likes=10, comments=1, fetched_at=now - timedelta(days=35)))
    db.add(VideoAnalyticsSnapshot(video_id=video.id, views=96, likes=10, comments=1, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] == "declining"


def test_growth_intelligence_declining_uploads_blocks_growing(db, sample_user):
    """Even with positive views growth, strongly declining uploads prevents 'growing' classification.

    Uploads in the previous period: 2 videos published between now-60 and now-30.
    Uploads in the current period: 0 new videos.
    uploads_growth = -100%, which fails the uploads_growth > -20 guard."""
    channel = Channel(
        youtube_channel_id="gi_upload_down", title="GIUploadDown", description="",
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video_prev_1 = Video(
        youtube_video_id="giv_up_prev1", title="Prev Upload 1", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=45),
        channel_id=channel.id,
    )
    video_prev_2 = Video(
        youtube_video_id="giv_up_prev2", title="Prev Upload 2", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=40),
        channel_id=channel.id,
    )
    video_earlier = Video(
        youtube_video_id="giv_up_early", title="Earlier Upload", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=90),
        channel_id=channel.id,
    )
    db.add_all([video_prev_1, video_prev_2, video_earlier])
    db.flush()

    now = datetime.now(timezone.utc)
    for v in [video_prev_1, video_prev_2, video_earlier]:
        db.add(VideoAnalyticsSnapshot(video_id=v.id, views=100, likes=10, comments=1, fetched_at=now - timedelta(days=35)))
        db.add(VideoAnalyticsSnapshot(video_id=v.id, views=105, likes=10, comments=1, fetched_at=now - timedelta(days=1)))
    db.flush()

    result = GrowthIntelligenceService.analyze_growth(db, sample_user.id, days=30)

    assert result["growth_status"] != "growing"
