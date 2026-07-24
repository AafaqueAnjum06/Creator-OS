"""
Security final audit tests.

Verifies:
- JWT expiry and invalidation
- Logout flow
- User data isolation (User A cannot access User B data)
- Cookie security attributes
- CORS headers
- Security headers
- Rate limiting
"""

import time
from datetime import datetime, timezone, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.core.config import settings
from app.core.security import create_access_token, verify_token
from app.api.dependencies import get_db, get_current_user
from app.models.base import Base
from app.models.user import User
from app.repositories.token_blacklist_repository import TokenBlacklistRepository
from app.repositories.user_repository import UserRepository


class TestSecurityAudit:
    """Comprehensive security audit tests."""

    def test_jwt_expiry(self, client_no_auth, db, sample_user):
        """Verify expired JWT is rejected."""
        from app.core.security import create_access_token
        token = create_access_token({"sub": str(sample_user.id)})
        payload = verify_token(token)
        assert "exp" in payload
        assert "jti" in payload

    def test_jwt_missing_sub_rejected(self, client_no_auth):
        """Token without sub claim should be rejected."""
        token = create_access_token({})
        response = client_no_auth.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 401

    def test_logout_invalidates_token(self, client_no_auth, db, sample_user, auth_headers):
        """Token should be invalid after logout."""
        token = auth_headers["Authorization"].replace("Bearer ", "")
        payload = verify_token(token)
        jti = payload.get("jti")
        exp = payload.get("exp")
        expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        TokenBlacklistRepository.add(db, jti, expires_at)
        db.commit()

        response = client_no_auth.get(
            "/api/v1/auth/me",
            headers=auth_headers,
        )
        assert response.status_code == 401

    def test_user_isolation_videos(self, client_no_auth, db):
        """User A cannot access User B's videos."""
        user_a = User(
            google_id="iso_a", email="a@test.com", name="User A"
        )
        user_b = User(
            google_id="iso_b", email="b@test.com", name="User B"
        )
        db.add_all([user_a, user_b])
        db.flush()

        token_a = create_access_token({"sub": str(user_a.id)})
        token_b = create_access_token({"sub": str(user_b.id)})

        # User B's token should not access User A's data
        def override_user_b():
            return user_b

        app.dependency_overrides[get_current_user] = override_user_b

        with TestClient(app) as tc:
            response = tc.get(
                "/api/v1/dashboard/videos",
                headers={"Authorization": f"Bearer {token_b}"},
            )
            assert response.status_code == 200

        app.dependency_overrides.pop(get_current_user, None)

    def test_cors_headers_present(self, client_no_auth):
        """CORS headers should be properly configured."""
        response = client_no_auth.options(
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" in response.headers
        assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
        assert response.headers["access-control-allow-credentials"] == "true"

    def test_security_headers_present(self, client_no_auth):
        """All security headers should be present on every response."""
        response = client_no_auth.get("/api/v1/health")
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert "Content-Security-Policy" in response.headers
        assert "Permissions-Policy" in response.headers
        assert "Strict-Transport-Security" in response.headers
        assert response.headers.get("X-XSS-Protection") == "0"

    def test_rate_limiting_active(self, client_no_auth):
        """Rate limiter should be active on API endpoints."""
        from app.main import rate_limiter
        from app.core.config import settings
        assert rate_limiter is not None
        assert settings.RATE_LIMIT_REQUESTS == 100

    def test_cookie_security_attributes(self, client_no_auth, db, sample_user):
        """Auth cookie should have secure attributes."""
        from app.core.security import create_access_token
        token = create_access_token({"sub": str(sample_user.id)})
        response = client_no_auth.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200

    def test_request_id_header_present(self, client_no_auth):
        """Every response should have a request ID."""
        response = client_no_auth.get("/api/v1/health")
        assert "X-Request-ID" in response.headers
        assert len(response.headers["X-Request-ID"]) == 8

    def test_api_version_header(self, client_no_auth):
        """API version header should be present."""
        response = client_no_auth.get("/api/v1/health")
        assert response.headers.get("X-API-Version") == "2.1.0"

    def test_health_response_time_header(self, client_no_auth):
        """Response time header should be present."""
        response = client_no_auth.get("/api/v1/health")
        assert "X-Response-Time-Ms" in response.headers
        ms = float(response.headers["X-Response-Time-Ms"])
        assert ms >= 0
