import pytest
from unittest.mock import patch

from app.repositories.user_repository import UserRepository
from app.utils.encryption import encrypt_token


def test_invalid_encrypted_token_returns_none(db):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_001",
        email="decrypt_test@example.com",
        name="Decrypt Test",
    )
    user.google_refresh_token = "garbage-invalid-ciphertext"
    db.flush()

    result = UserRepository.get_refresh_token(db, user.id)

    assert result is None


def test_decrypt_failure_logs_warning(db, caplog):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_002",
        email="decrypt_test2@example.com",
        name="Decrypt Test 2",
    )
    user.google_refresh_token = "garbage-invalid-ciphertext"
    db.flush()

    caplog.clear()
    with caplog.at_level("WARNING"):
        UserRepository.get_refresh_token(db, user.id)

    assert any(
        "Failed to decrypt Google refresh token" in record.message
        and str(user.id) in record.message
        for record in caplog.records
    )


def test_valid_token_still_decrypts(db):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_003",
        email="decrypt_test3@example.com",
        name="Decrypt Test 3",
    )
    UserRepository.update_refresh_token(db, user, "ya29.a0AfH6SMC6ValidToken")
    db.commit()

    result = UserRepository.get_refresh_token(db, user.id)

    assert result == "ya29.a0AfH6SMC6ValidToken"


def test_no_raw_ciphertext_returned(db):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_004",
        email="decrypt_test4@example.com",
        name="Decrypt Test 4",
    )
    user.google_refresh_token = "some-encrypted-garbage"
    db.flush()

    result = UserRepository.get_refresh_token(db, user.id)

    assert result is None
    assert result != "some-encrypted-garbage"


def test_no_token_returns_none(db):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_005",
        email="decrypt_test5@example.com",
        name="Decrypt Test 5",
    )

    result = UserRepository.get_refresh_token(db, user.id)

    assert result is None


def test_nonexistent_user_returns_none(db):
    result = UserRepository.get_refresh_token(db, 99999)

    assert result is None


def test_mocked_decrypt_failure_logs_and_returns_none(db, caplog):
    user = UserRepository.create(
        db,
        google_id="decrypt_test_006",
        email="decrypt_test6@example.com",
        name="Decrypt Test 6",
    )
    valid_encrypted = encrypt_token("ya29.real-token")
    user.google_refresh_token = valid_encrypted
    db.flush()

    with patch("app.repositories.user_repository.decrypt_token") as mock_decrypt:
        mock_decrypt.side_effect = Exception("Corrupted key")
        result = UserRepository.get_refresh_token(db, user.id)

    assert result is None
    assert any(
        "Failed to decrypt" in record.message
        and str(user.id) in record.message
        for record in caplog.records
    )
