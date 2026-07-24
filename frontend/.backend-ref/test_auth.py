import pytest


def test_get_me_authenticated(client, sample_user):
    """Test /auth/me returns user data for authenticated user."""
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["email"] == sample_user.email
    assert data["data"]["name"] == sample_user.name


def test_get_me_unauthenticated(client_no_auth):
    """Test /auth/me returns 401 for unauthenticated request."""
    response = client_no_auth.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_get_me_invalid_token(client_no_auth):
    """Test /auth/me returns 401 with invalid token."""
    response = client_no_auth.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.token.here"}
    )
    assert response.status_code == 401
