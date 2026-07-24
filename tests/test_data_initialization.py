import pytest
from unittest.mock import patch, MagicMock

from app.services.data_initialization_service import DataInitializationService
from app.repositories.channel_repository import ChannelRepository
from app.repositories.user_repository import UserRepository
from app.models.channel import Channel


def _setup_refresh_token(db, sample_user):
    UserRepository.update_refresh_token(db, sample_user, "test_refresh_token_for_testing")
    db.flush()


def test_prepare_user_data_no_token(db, sample_user):
    result = DataInitializationService.prepare_user_data(db, sample_user.id)
    assert result["status"] == "no_token"
    assert result["channels"] == 0


@patch("app.services.data_initialization_service.GoogleTokenService.refresh_access_token")
@patch("app.services.data_initialization_service.execute_sync_pipeline")
@patch("app.services.data_initialization_service.finalize_sync_pipeline")
def test_prepare_user_data_single_channel(
    mock_finalize, mock_sync_pipeline, mock_refresh_token, db, sample_user
):
    _setup_refresh_token(db, sample_user)
    mock_refresh_token.return_value = "fake_access_token"
    mock_sync_pipeline.return_value = {
        "channels": ["Chan 1"],
        "channel_objects": [MagicMock(spec=Channel)],
        "videos_created": 1,
        "analytics_synced": 5,
    }

    with patch("app.services.data_initialization_service.DataInitializationService._initialize_snapshots") as mock_snapshots:
        mock_snapshots.return_value = 0
        result = DataInitializationService.prepare_user_data(db, sample_user.id)

    assert result["status"] == "synced"
    assert result["channels"] == 1
    assert result["videos"] == 1
    assert result["analytics"] == 5


@patch("app.services.data_initialization_service.GoogleTokenService.refresh_access_token")
@patch("app.services.data_initialization_service.execute_sync_pipeline")
@patch("app.services.data_initialization_service.finalize_sync_pipeline")
def test_prepare_user_data_multi_channel(
    mock_finalize, mock_sync_pipeline, mock_refresh_token, db, sample_user
):
    _setup_refresh_token(db, sample_user)
    mock_refresh_token.return_value = "fake_access_token"
    mock_sync_pipeline.return_value = {
        "channels": ["Chan 1", "Chan 2", "Chan 3"],
        "channel_objects": [MagicMock(spec=Channel) for _ in range(3)],
        "videos_created": 3,
        "analytics_synced": 5,
    }

    with patch("app.services.data_initialization_service.DataInitializationService._initialize_snapshots") as mock_snapshots:
        mock_snapshots.return_value = 0
        result = DataInitializationService.prepare_user_data(db, sample_user.id)

    assert result["status"] == "synced"
    assert result["channels"] == 3
    assert result["videos"] == 3
    assert result["analytics"] == 5


def test_fallback_to_db_multi_channel(db, sample_user):
    ChannelRepository.create(
        db, youtube_channel_id="existing_1", title="Existing 1",
        description=None, thumbnail_url=None,
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    ChannelRepository.create(
        db, youtube_channel_id="existing_2", title="Existing 2",
        description=None, thumbnail_url=None,
        subscriber_count=0, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.flush()

    result = DataInitializationService.prepare_user_data(db, sample_user.id)

    assert result["status"] == "no_token"
    assert result["channels"] == 0
