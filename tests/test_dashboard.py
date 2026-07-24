import pytest
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from datetime import datetime, timezone


@pytest.fixture
def channel_with_data(db, sample_user):
    """Create a channel with videos and analytics for testing."""
    channel = Channel(
        youtube_channel_id="test_ch_001",
        title="Test Channel",
        description="Test Description",
        thumbnail_url=None,
        subscriber_count=100,
        video_count=2,
        view_count=5000,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)

    video1 = Video(
        youtube_video_id="vid_001",
        title="Video 1",
        description="Desc 1",
        published_at=datetime.now(timezone.utc),
        thumbnail_url=None,
        channel_id=channel.id,
    )
    video2 = Video(
        youtube_video_id="vid_002",
        title="Video 2",
        description="Desc 2",
        published_at=datetime.now(timezone.utc),
        thumbnail_url=None,
        channel_id=channel.id,
    )
    db.add(video1)
    db.add(video2)
    db.flush()
    db.refresh(video1)
    db.refresh(video2)

    analytics1 = VideoAnalytics(
        video_id=video1.id, views=1000, likes=50, comments=10
    )
    analytics2 = VideoAnalytics(
        video_id=video2.id, views=500, likes=25, comments=5
    )
    db.add(analytics1)
    db.add(analytics2)
    db.flush()

    return channel, [video1, video2]


def test_overview_no_channel(client, sample_user, db):
    """Test overview when user has no channel."""
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True


def test_overview_with_channel(client, sample_user, db, channel_with_data):
    """Test overview returns channel and analytics data."""
    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert ("channel" in data["data"] and "channels" in data["data"]) or "message" in data["data"]


def test_videos_no_channel(client, sample_user, db):
    """Test videos endpoint with no channel returns empty list."""
    response = client.get("/api/v1/dashboard/videos")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["items"] == []
    assert data["data"]["total"] == 0


def test_videos_with_data(client, sample_user, db, channel_with_data):
    """Test videos endpoint returns paginated video list."""
    response = client.get("/api/v1/dashboard/videos")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["total"] == 2
    assert len(data["data"]["items"]) == 2
    assert data["data"]["page"] == 1


def test_videos_pagination(client, sample_user, db, channel_with_data):
    """Test videos pagination with page_size=1."""
    response = client.get("/api/v1/dashboard/videos?page_size=1")
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["page_size"] == 1
    assert data["data"]["total"] == 2
    assert len(data["data"]["items"]) == 1


def test_growth_no_channel(client, sample_user, db):
    """Test growth endpoint with no channel returns empty list."""
    response = client.get("/api/v1/dashboard/growth")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["items"] == []


def test_top_videos_no_channel(client, sample_user, db):
    """Test top-videos with no channel returns empty list."""
    response = client.get("/api/v1/dashboard/top-videos")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"] == []


def test_top_videos_with_data(client, sample_user, db, channel_with_data):
    """Test top-videos returns videos sorted by views."""
    response = client.get("/api/v1/dashboard/top-videos")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) == 2
    assert data["data"][0]["views"] >= data["data"][1]["views"]


def test_dashboard_channel_video_count_uses_db_not_stale_cache(
    client, sample_user, db, channel_with_data,
):
    """video_count should reflect actual DB count, not stale Channel.video_count."""
    channel, videos = channel_with_data

    channel.video_count = 999

    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()["data"]

    assert data["channel"]["videos"] == 2
    assert data["channel"]["videos"] != 999


def test_dashboard_multi_channel_aggregates_video_counts(
    client, sample_user, db, channel_with_data,
):
    """Multi-channel dashboard should count videos correctly per channel."""
    channel, existing_videos = channel_with_data

    channel2 = Channel(
        youtube_channel_id="test_ch_002",
        title="Second Channel",
        description="",
        subscriber_count=200,
        video_count=999,
        view_count=10000,
        user_id=sample_user.id,
    )
    db.add(channel2)
    db.flush()

    video3 = Video(
        youtube_video_id="vid_003",
        title="Video 3",
        description="Desc 3",
        published_at=datetime.now(timezone.utc),
        channel_id=channel2.id,
    )
    db.add(video3)
    db.flush()

    response = client.get("/api/v1/dashboard/overview")
    assert response.status_code == 200
    data = response.json()["data"]

    assert len(data["channels"]) == 2
    assert data["channels"][0]["videos"] == 2
    assert data["channels"][0]["title"] == "Test Channel"
    assert data["channels"][1]["videos"] == 1
    assert data["channels"][1]["title"] == "Second Channel"
    assert data["channels"][1]["videos"] != 999

    assert data["totals"]["videos"] == 3
