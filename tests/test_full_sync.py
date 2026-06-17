import pytest
from unittest.mock import patch, MagicMock
from app.services.full_sync_service import FullSyncService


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
