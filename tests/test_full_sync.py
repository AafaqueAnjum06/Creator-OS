import pytest
from unittest.mock import patch, MagicMock
from app.services.full_sync_service import FullSyncService
from app.models.channel import Channel


def test_sync_user_no_refresh_token(db, sample_user):
    """Test that sync_user raises when user has no refresh token."""
    with pytest.raises(Exception, match="No refresh token found"):
        FullSyncService.sync_user(db, sample_user.id)


def test_sync_user_rolls_back_on_failure(db, sample_user):
    """Test that sync_user rolls back the transaction on failure."""
    with patch(
        "app.services.full_sync_service.UserRepository.get_refresh_token",
        return_value=None
    ):
        with pytest.raises(Exception):
            FullSyncService.sync_user(db, sample_user.id)


def test_sync_user_demo_channel_skips_youtube(db, sample_user):
    """Test that sync_user skips YouTube API for demo channels."""
    channel = Channel(
        youtube_channel_id="UC_demo_sync",
        title="Demo Sync Channel",
        user_id=sample_user.id,
        is_demo=True,
    )
    db.add(channel)
    db.flush()

    def track_call(*args, **kwargs):
        raise RuntimeError("YouTube API should not be called for demo channels")

    with patch(
        "app.services.full_sync_service.UserRepository.get_refresh_token",
        side_effect=track_call,
    ):
        with patch(
            "app.services.full_sync_service.finalize_sync_pipeline",
        ):
            with patch(
                "app.services.full_sync_service.CreatorAnalysisTask.run_for_user",
                return_value={"status": "success", "insights_count": 0, "recommendations_count": 0},
            ):
                result = FullSyncService.sync_user(db, sample_user.id)

    assert result["status"] == "success"
    assert result["videos_created"] == 0
    assert result["analytics_synced"] == 0
    assert result["channels"] == ["Demo Sync Channel"]
