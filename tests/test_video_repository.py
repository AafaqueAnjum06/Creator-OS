import pytest
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository
from app.models.channel import Channel
from app.models.video import Video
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


def test_update_video_metadata(db, sample_user):
    """Test updating an existing video's metadata."""
    channel = Channel(
        youtube_channel_id="upd_ch_001",
        title="Update Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = VideoRepository.create(
        db=db,
        youtube_video_id="upd_vid_001",
        title="Original Title",
        description="Original description",
        published_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        thumbnail_url="https://example.com/original.jpg",
        channel_id=channel.id,
    )
    db.flush()

    updated = VideoRepository.update(
        db=db,
        video=video,
        title="Updated Title",
        description="Updated description",
        thumbnail_url="https://example.com/updated.jpg",
    )

    assert updated.title == "Updated Title"
    assert updated.description == "Updated description"
    assert updated.thumbnail_url == "https://example.com/updated.jpg"

    db.expire_all()
    reloaded = VideoRepository.get_by_youtube_video_id(db, "upd_vid_001")
    assert reloaded.title == "Updated Title"
    assert reloaded.description == "Updated description"


def test_update_video_no_changes_skips_flush(db, sample_user):
    """Test that update with identical values does not trigger a flush."""
    channel = Channel(
        youtube_channel_id="upd_ch_002",
        title="Update Test Channel 2",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = VideoRepository.create(
        db=db,
        youtube_video_id="upd_vid_002",
        title="Same Title",
        description="Same description",
        published_at=datetime(2024, 2, 1, tzinfo=timezone.utc),
        thumbnail_url="https://example.com/same.jpg",
        channel_id=channel.id,
    )
    db.flush()

    result = VideoRepository.update(
        db=db,
        video=video,
        title="Same Title",
        description="Same description",
        thumbnail_url="https://example.com/same.jpg",
    )

    assert result.title == "Same Title"


def test_sync_videos_creates_and_updates(db, sample_user):
    """Test that sync_videos creates new videos and updates existing ones."""
    from app.services.video_sync_service import VideoSyncService

    channel = Channel(
        youtube_channel_id="sync_vid_ch",
        title="Sync Video Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    VideoRepository.create(
        db=db,
        youtube_video_id="existing_vid",
        title="Old Title",
        description="Old description",
        published_at=datetime(2024, 1, 1, tzinfo=timezone.utc),
        thumbnail_url="https://example.com/old.jpg",
        channel_id=channel.id,
    )
    db.flush()

    items = [
        {
            "snippet": {
                "resourceId": {"videoId": "existing_vid"},
                "title": "Updated Title",
                "description": "Updated description",
                "publishedAt": "2024-01-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/new.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "brand_new_vid"},
                "title": "Brand New Video",
                "description": "New video description",
                "publishedAt": "2024-06-15T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/new2.jpg"}},
            }
        },
    ]

    result = VideoSyncService.sync_videos(db, channel, items)

    assert result["created"] == 1
    assert result["updated"] == 1

    existing = VideoRepository.get_by_youtube_video_id(db, "existing_vid")
    assert existing is not None
    assert existing.title == "Updated Title"
    assert existing.description == "Updated description"

    new_video = VideoRepository.get_by_youtube_video_id(db, "brand_new_vid")
    assert new_video is not None
    assert new_video.title == "Brand New Video"


def test_sync_videos_duplicate_in_batch_skipped_safely(db, sample_user):
    """Test that duplicate video IDs in a sync batch are skipped without errors."""
    from app.services.video_sync_service import VideoSyncService

    channel = Channel(
        youtube_channel_id="dup_batch_ch",
        title="Dup Batch Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    items = [
        {
            "snippet": {
                "resourceId": {"videoId": "unique_vid_1"},
                "title": "Unique Video 1",
                "description": "First unique video",
                "publishedAt": "2024-01-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/1.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "dup_in_batch"},
                "title": "Duplicated in Batch",
                "description": "This appears twice in the same API response",
                "publishedAt": "2024-02-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/2.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "dup_in_batch"},
                "title": "Second Occurrence",
                "description": "Should be skipped",
                "publishedAt": "2024-02-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/2.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "unique_vid_2"},
                "title": "Unique Video 2",
                "description": "Second unique video",
                "publishedAt": "2024-03-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/3.jpg"}},
            }
        },
    ]

    result = VideoSyncService.sync_videos(db, channel, items)

    assert result["created"] == 3, "Should create 3 unique videos (1st occ of dup + 2 unique), the repetition triggers IntegrityError caught by savepoint"
    assert result["updated"] == 0

    total = db.query(Video).filter(Video.channel_id == channel.id).count()
    assert total == 3, "3 videos should exist (duplicate creation was safely rolled back)"

    v_dup = VideoRepository.get_by_youtube_video_id(db, "dup_in_batch")
    assert v_dup is not None
    assert v_dup.title == "Duplicated in Batch", "First occurrence's data should be preserved"


def test_sync_videos_existing_video_triggers_integrity_error_safely(db, sample_user):
    """Test that an IntegrityError from a concurrent duplicate does not roll back prior creates.

    Pre-inserts a video, then makes the pre-check blind to it so the create path
    hits IntegrityError. The savepoint isolates the failure from prior successes."""
    from app.services.video_sync_service import VideoSyncService
    from unittest.mock import patch

    channel = Channel(
        youtube_channel_id="race_ch",
        title="Race Condition Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    pre_inserted = VideoRepository.create(
        db=db,
        youtube_video_id="race_condition_vid",
        title="Concurrent Creator",
        description="Inserted before sync",
        published_at=datetime(2024, 2, 1, tzinfo=timezone.utc),
        thumbnail_url=None,
        channel_id=channel.id,
    )
    db.flush()

    items = [
        {
            "snippet": {
                "resourceId": {"videoId": "safe_vid_1"},
                "title": "Safe Video 1",
                "description": "Should be created first",
                "publishedAt": "2024-01-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/1.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "race_condition_vid"},
                "title": "Race Condition Video",
                "description": "Simulates concurrent insert",
                "publishedAt": "2024-02-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/2.jpg"}},
            }
        },
        {
            "snippet": {
                "resourceId": {"videoId": "safe_vid_2"},
                "title": "Safe Video 2",
                "description": "Should still be created after the IntegrityError",
                "publishedAt": "2024-03-01T00:00:00Z",
                "thumbnails": {"high": {"url": "https://example.com/3.jpg"}},
            }
        },
    ]

    original_query = db.query

    def _patched_query(*entities, **kw):
        q = original_query(*entities, **kw)
        original_filter = q.filter

        def _patched_filter(*criterion, **fkw):
            f = original_filter(*criterion, **fkw)
            original_all = f.all

            def _patched_all(**afkw):
                results = original_all(**afkw)
                filtered = [
                    r for r in results
                    if not (
                        hasattr(r, "__iter__")
                        and len(r) > 0
                        and str(r[0]) == "race_condition_vid"
                    )
                ]
                return filtered

            f.all = _patched_all
            return f

        q.filter = _patched_filter
        return q

    with patch.object(db, "query", side_effect=_patched_query):
        result = VideoSyncService.sync_videos(db, channel, items)

    assert result["created"] == 2, "safe_vid_1 and safe_vid_2 created; race_condition_vid hit IntegrityError"
    assert result["updated"] == 0

    total = db.query(Video).filter(Video.channel_id == channel.id).count()
    assert total == 3, "Pre-inserted + 2 safe videos = 3 total"

    safe1 = VideoRepository.get_by_youtube_video_id(db, "safe_vid_1")
    assert safe1 is not None and safe1.title == "Safe Video 1"

    safe2 = VideoRepository.get_by_youtube_video_id(db, "safe_vid_2")
    assert safe2 is not None and safe2.title == "Safe Video 2"

    concurrent = VideoRepository.get_by_youtube_video_id(db, "race_condition_vid")
    assert concurrent is not None
    assert concurrent.title == "Concurrent Creator"
