import pytest
from app.core.security import create_access_token, verify_token


def test_create_and_verify_token():
    """Test full JWT creation and verification cycle."""
    token = create_access_token({"sub": "123"})
    payload = verify_token(token)
    assert payload["sub"] == "123"


def test_verify_empty_token():
    """Test that empty token raises an exception."""
    with pytest.raises(Exception):
        verify_token("")


def test_verify_malformed_token():
    """Test that malformed token raises an exception."""
    with pytest.raises(Exception):
        verify_token("not.a.valid.jwt.token.format")
from app.core.security import create_access_token
from app.core.security import verify_token

token = create_access_token(
    {"sub": "123"}
)

payload = verify_token(token)

print(payload)