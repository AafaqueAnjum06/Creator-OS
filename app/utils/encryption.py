import hashlib
import base64
import os

from cryptography.fernet import Fernet

from app.core.config import settings


def _get_fernet_key() -> bytes:
    key = settings.GOOGLE_TOKEN_ENCRYPTION_KEY
    if not key:
        testing = os.getenv("TESTING", "").lower() in ("1", "true", "yes")
        if not testing:
            raise RuntimeError(
                "GOOGLE_TOKEN_ENCRYPTION_KEY is not configured. "
                "Set it in your .env file to a valid Fernet key. "
                "You can generate one with: python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
        return _get_test_key()
    if isinstance(key, str):
        key = key.encode()
    try:
        Fernet(key)
        return key
    except Exception as e:
        raise RuntimeError(
            f"GOOGLE_TOKEN_ENCRYPTION_KEY is invalid: {e}"
        ) from e


def _get_test_key() -> bytes:
    digest = hashlib.sha256(b"test-encryption-key-for-testing-only").digest()
    return base64.urlsafe_b64encode(digest)


def _get_legacy_key() -> bytes:
    digest = hashlib.sha256(settings.JWT_SECRET_KEY.encode()).digest()
    return base64.urlsafe_b64encode(digest)


_fernet = Fernet(_get_fernet_key())
_legacy_fernet = Fernet(_get_legacy_key())


def encrypt_token(plaintext: str) -> str:
    return _fernet.encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    try:
        return _fernet.decrypt(ciphertext.encode()).decode()
    except Exception:
        return _legacy_fernet.decrypt(ciphertext.encode()).decode()
