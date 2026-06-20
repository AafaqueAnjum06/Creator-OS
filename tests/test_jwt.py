import pytest
from app.core.security import create_access_token, verify_token


def test_create_access_token():
    """Test that JWT creation returns a valid token string."""
    token = create_access_token({"sub": "123"})
    assert isinstance(token, str)
    assert len(token) > 0


def test_verify_valid_token():
    """Test that a valid token can be verified and decoded."""
    token = create_access_token({"sub": "123"})
    payload = verify_token(token)
    assert payload["sub"] == "123"


def test_verify_token_contains_exp():
    """Test that token payload contains expiration."""
    token = create_access_token({"sub": "456"})
    payload = verify_token(token)
    assert "exp" in payload


def test_verify_invalid_token():
    """Test that an invalid token raises an exception."""
    with pytest.raises(Exception):
        verify_token("invalid.token.string")


def test_verify_expired_token():
    """Test that an expired token raises an exception."""
    from datetime import datetime, timedelta, timezone
    import jwt
    from app.core.config import settings

    # Create an already-expired token
    expire = datetime.now(timezone.utc) - timedelta(minutes=1)
    payload = {"sub": "789", "exp": expire}
    expired_token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM
    )

    with pytest.raises(Exception):
        verify_token(expired_token)


def test_token_with_wrong_secret():
    """Test that a token signed with wrong secret fails verification."""
    import jwt

    payload = {"sub": "999"}
    wrong_token = jwt.encode(payload, "wrong-secret", algorithm="HS256")

    with pytest.raises(Exception):
        verify_token(wrong_token)
from app.core.security import create_access_token

token = create_access_token(
    {"sub": "123"}
)

print(token)