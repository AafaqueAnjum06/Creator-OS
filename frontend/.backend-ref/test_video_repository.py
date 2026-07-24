import pytest
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository
from app.models.channel import Channel
from datetime import datetime, timezone


def test_create_video(db, sample_user):
    """Test creating a video via repository."""
    channel = Channel(
        youtube_channel_id="vid_repo_ch_001",
        title="Video Repo Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)

    video = VideoRepository.create(
        db=db,
        youtube_video_id="vid_repo_test_001",
        title="Repository Video Test",
        description="Testing",
        published_at=datetime.now(timezone.utc),
        thumbnail_url=None,
        channel_id=channel.id,
    )
    db.commit()

    found = VideoRepository.get_by_youtube_video_id(db, "vid_repo_test_001")
    assert found is not None
    assert found.title == "Repository Video Test"


def test_get_by_channel_id(db, sample_user):
    """Test retrieving videos by channel ID."""
    channel = Channel(
        youtube_channel_id="vid_repo_ch_002",
        title="Video Repo Test Channel 2",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)

    VideoRepository.create(
        db=db,
        youtube_video_id="vid_repo_test_002",
        title="Video A",
        description=None,
        published_at=datetime.now(timezone.utc),
        thumbnail_url=None,
        channel_id=channel.id,
    )
    db.commit()

    videos = VideoRepository.get_by_channel_id(db, channel.id)
    assert len(videos) >= 1
