import pytest
from app.repositories.user_repository import UserRepository


def test_get_by_email_returns_none_for_missing(db):
    """Test that get_by_email returns None when user doesn't exist."""
    result = UserRepository.get_by_email(db, "nonexistent@example.com")
    assert result is None


def test_create_and_retrieve_user(db):
    """Test creating a user and retrieving it."""
    user = UserRepository.create(
        db,
        google_id="repo_test_001",
        email="repo_test@example.com",
        name="Repo Test User",
    )
    db.commit()

    found = UserRepository.get_by_email(db, "repo_test@example.com")
    assert found is not None
    assert found.email == "repo_test@example.com"
