from app.utils.encryption import encrypt_token, decrypt_token


def test_encrypt_decrypt_roundtrip():
    plaintext = "ya29.a0AfH6SMC6FakeTokenValueForTesting"
    encrypted = encrypt_token(plaintext)
    assert encrypted != plaintext
    assert isinstance(encrypted, str)
    decrypted = decrypt_token(encrypted)
    assert decrypted == plaintext


def test_encryption_produces_different_outputs():
    token = "1//0gT7FakeToken"
    e1 = encrypt_token(token)
    e2 = encrypt_token(token)
    assert e1 != e2


def test_decrypt_invalid_token_raises():
    from cryptography.fernet import InvalidToken
    import pytest
    with pytest.raises(InvalidToken):
        decrypt_token("not-a-valid-encrypted-token")


def test_decrypt_plaintext_fails():
    from cryptography.fernet import InvalidToken
    import pytest
    with pytest.raises(InvalidToken):
        decrypt_token("ya29.plaintext-token")


def test_encrypt_empty_string():
    encrypted = encrypt_token("")
    decrypted = decrypt_token(encrypted)
    assert decrypted == ""


def test_encrypt_long_token():
    long_token = "x" * 1000
    encrypted = encrypt_token(long_token)
    decrypted = decrypt_token(encrypted)
    assert decrypted == long_token


def test_missing_encryption_key_raises():
    import os
    import pytest
    from unittest.mock import patch
    from app.utils.encryption import _get_fernet_key
    from app.core.config import settings

    with patch.object(settings, 'GOOGLE_TOKEN_ENCRYPTION_KEY', ''):
        with patch.dict(os.environ, {'TESTING': '0'}):
            with pytest.raises(RuntimeError, match="GOOGLE_TOKEN_ENCRYPTION_KEY"):
                _get_fernet_key()


def test_legacy_decrypt_fallback():
    from app.utils.encryption import _get_legacy_key, _get_fernet_key
    from cryptography.fernet import Fernet

    new_key = _get_fernet_key()
    legacy_key = _get_legacy_key()

    if new_key == legacy_key:
        pytest.skip("New and legacy keys are the same in this environment")

    legacy_fernet = Fernet(legacy_key)
    plaintext = "legacy-encrypted-token-value"
    legacy_encrypted = legacy_fernet.encrypt(plaintext.encode()).decode()

    from app.utils.encryption import decrypt_token
    decrypted = decrypt_token(legacy_encrypted)
    assert decrypted == plaintext
