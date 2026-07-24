from unittest.mock import patch, MagicMock
from datetime import datetime, timezone

from app.services.historical_snapshot_service import HistoricalSnapshotService
from app.models.video import Video
from app.models.channel import Channel
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot


def test_try_youtube_analytics_converts_daily_to_cumulative(db, sample_user):
    """YouTube Analytics daily rows are converted to cumulative snapshots."""
    channel = Channel(
        youtube_channel_id="test_ch",
        title="Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="vid_1",
        title="Test Video",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 1),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    mock_rows = [
        ["2024-01-01", "vid_1", "100", "10", "5"],
        ["2024-01-02", "vid_1", "150", "8", "3"],
        ["2024-01-03", "vid_1", "50", "2", "1"],
    ]

    with patch(
        "app.services.historical_snapshot_service.build",
    ) as mock_build:
        mock_youtube_analytics = MagicMock()
        mock_build.return_value = mock_youtube_analytics
        mock_youtube_analytics.reports().query().execute.return_value = {
            "rows": mock_rows,
        }

        created = HistoricalSnapshotService._try_youtube_analytics(
            db,
            access_token="fake_token",
            channel=channel,
            videos=[video],
            current_stats={},
        )

    assert created == 3

    db.flush()

    snapshots = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.video_id == video.id)
        .order_by(VideoAnalyticsSnapshot.fetched_at)
        .all()
    )
    assert len(snapshots) == 3

    assert snapshots[0].views == 100
    assert snapshots[0].likes == 10
    assert snapshots[0].comments == 5

    assert snapshots[1].views == 250
    assert snapshots[1].likes == 18
    assert snapshots[1].comments == 8

    assert snapshots[2].views == 300
    assert snapshots[2].likes == 20
    assert snapshots[2].comments == 9

    for snapshot in snapshots:
        assert snapshot.snapshot_source == "YOUTUBE_ANALYTICS"
        assert snapshot.confidence_score == 0.95


def test_try_youtube_analytics_handles_multiple_videos(db, sample_user):
    """Multiple videos each get independent cumulative snapshots."""
    channel = Channel(
        youtube_channel_id="test_ch2",
        title="Test Channel 2",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video1 = Video(
        youtube_video_id="vid_a",
        title="Video A",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 1),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    video2 = Video(
        youtube_video_id="vid_b",
        title="Video B",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 2),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    db.add_all([video1, video2])
    db.flush()

    mock_rows = [
        ["2024-01-01", "vid_a", "200", "20", "10"],
        ["2024-01-02", "vid_a", "100", "10", "5"],
        ["2024-01-01", "vid_b", "50", "5", "2"],
    ]

    with patch(
        "app.services.historical_snapshot_service.build",
    ) as mock_build:
        mock_youtube_analytics = MagicMock()
        mock_build.return_value = mock_youtube_analytics
        mock_youtube_analytics.reports().query().execute.return_value = {
            "rows": mock_rows,
        }

        created = HistoricalSnapshotService._try_youtube_analytics(
            db,
            access_token="fake_token",
            channel=channel,
            videos=[video1, video2],
            current_stats={},
        )

    assert created == 3

    db.flush()

    snapshots_a = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.video_id == video1.id)
        .order_by(VideoAnalyticsSnapshot.fetched_at)
        .all()
    )
    assert len(snapshots_a) == 2
    assert snapshots_a[0].views == 200
    assert snapshots_a[1].views == 300

    snapshots_b = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.video_id == video2.id)
        .order_by(VideoAnalyticsSnapshot.fetched_at)
        .all()
    )
    assert len(snapshots_b) == 1
    assert snapshots_b[0].views == 50
