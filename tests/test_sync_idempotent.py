from unittest.mock import patch
from datetime import datetime

from app.services.sync_service import SyncService
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot


def test_sync_channel_analytics_idempotent_snapshots(db, sample_user):
    """Calling _sync_channel_analytics twice with same data creates no duplicate snapshots."""
    channel = Channel(
        youtube_channel_id="sync_idem_ch",
        title="Idempotent Sync Channel",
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
        youtube_video_id="vid_1",
        title="Video 1",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 1),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    video2 = Video(
        youtube_video_id="vid_2",
        title="Video 2",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 2),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    db.add_all([video1, video2])
    db.flush()

    mock_stats = [
        {
            "id": "vid_1",
            "statistics": {"viewCount": "1000", "likeCount": "100", "commentCount": "50"},
            "contentDetails": {"duration": "PT5M30S"},
        },
        {
            "id": "vid_2",
            "statistics": {"viewCount": "2000", "likeCount": "200", "commentCount": "100"},
            "contentDetails": {"duration": "PT10M"},
        },
    ]

    with patch(
        "app.services.sync_service.YouTubeService.get_all_video_statistics",
        return_value=mock_stats,
    ):
        result1 = SyncService._sync_channel_analytics(
            db, "fake_token", channel,
        )
        assert result1 == 2

        total_snapshots_after_first = (
            db.query(VideoAnalyticsSnapshot).count()
        )

        result2 = SyncService._sync_channel_analytics(
            db, "fake_token", channel,
        )
        assert result2 == 0

        total_snapshots_after_second = (
            db.query(VideoAnalyticsSnapshot).count()
        )
        assert total_snapshots_after_second == total_snapshots_after_first


def test_sync_channel_analytics_creates_snapshot_on_change(db, sample_user):
    """When stats change, a new snapshot is created."""
    channel = Channel(
        youtube_channel_id="sync_change_ch",
        title="Change Sync Channel",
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
        youtube_video_id="vid_change",
        title="Changing Video",
        description=None,
        duration=None,
        published_at=datetime(2024, 1, 1),
        thumbnail_url=None,
        is_active=True,
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    first_stats = [
        {
            "id": "vid_change",
            "statistics": {"viewCount": "500", "likeCount": "50", "commentCount": "25"},
            "contentDetails": {},
        },
    ]

    with patch(
        "app.services.sync_service.YouTubeService.get_all_video_statistics",
        return_value=first_stats,
    ):
        result1 = SyncService._sync_channel_analytics(
            db, "fake_token", channel,
        )
        assert result1 == 1

    changed_stats = [
        {
            "id": "vid_change",
            "statistics": {"viewCount": "600", "likeCount": "60", "commentCount": "30"},
            "contentDetails": {},
        },
    ]

    with patch(
        "app.services.sync_service.YouTubeService.get_all_video_statistics",
        return_value=changed_stats,
    ):
        result2 = SyncService._sync_channel_analytics(
            db, "fake_token", channel,
        )
        assert result2 == 1

    snapshots = (
        db.query(VideoAnalyticsSnapshot)
        .filter(VideoAnalyticsSnapshot.video_id == video.id)
        .order_by(VideoAnalyticsSnapshot.fetched_at)
        .all()
    )
    assert len(snapshots) == 2
    assert snapshots[0].views == 500
    assert snapshots[1].views == 600
