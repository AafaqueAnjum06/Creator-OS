import pytest
from unittest.mock import patch
from app.services.sync_service import SyncService
from app.models.channel import Channel


def test_sync_analytics_no_channel(db, sample_user):
    """Test that sync_analytics raises when channel not connected."""
    with pytest.raises(Exception):
        SyncService.sync_analytics(db, sample_user.id)


def test_sync_analytics_no_refresh_token(db, sample_user):
    """Test sync_analytics fails when user has no refresh token."""
    channel = Channel(
        youtube_channel_id="sync_test_ch",
        title="Sync Test Channel",
        description=None,
        thumbnail_url=None,
        subscriber_count=0,
        video_count=0,
        view_count=0,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    with pytest.raises(Exception):
        SyncService.sync_analytics(db, sample_user.id)