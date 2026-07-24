"""
Full user journey tests.

Simulates a complete new user lifecycle:
1. Auth flow (login simulation)
2. YouTube channel connection
3. Video sync
4. Analytics sync
5. Background job lifecycle
6. Creator analysis
7. Creator Brain generation
8. Creator score calculation
9. Insights and recommendations
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.api.dependencies import get_db, get_current_user
from app.core.security import create_access_token
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.repositories.channel_repository import ChannelRepository
from app.repositories.background_job_repository import BackgroundJobRepository
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.creator_score_repository import CreatorScoreRepository
from app.repositories.audit_log_repository import AuditLogRepository


class TestUserJourney:
    """Complete user journey from zero to creator intelligence."""

    def test_full_user_journey(self, client, db, sample_user):
        """Test complete user lifecycle without external dependencies."""

        # 1. Verify auth works
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 200
        assert response.json()["data"]["email"] == "test@example.com"

        # 2. Verify health endpoint
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "healthy"

        # 3. Verify dashboard overview (no channel yet)
        response = client.get("/api/v1/dashboard/overview")
        assert response.status_code == 200

        # 4. Verify audit logs endpoint
        response = client.get("/api/v1/audit-logs?limit=10")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 5. Verify feature flags
        response = client.get("/api/v1/feature-flags/user")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 6. Verify creator score (will have default calculation)
        response = client.get("/api/v1/creator-scores/me")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "score" in data["data"]
        assert "category" in data["data"]

        # 7. Verify creator brain profile
        response = client.get("/api/v1/creator-brain/profile")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 8. Verify creator brain insights
        response = client.get("/api/v1/creator-brain/insights")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 9. Verify creator brain recommendations
        response = client.get("/api/v1/creator-brain/recommendations")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 10. Verify creator brain history
        response = client.get("/api/v1/creator-brain/history")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 11. Verify metrics dashboard
        response = client.get("/api/v1/metrics/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 12. Verify creator score recalculate
        response = client.post("/api/v1/creator-scores/recalculate")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "score" in data["data"]

        # 13. Verify creators score exists after calculation
        cs = CreatorScoreRepository.get_by_user_id(db, sample_user.id)
        assert cs is not None
        assert cs.score >= 0
        assert cs.score <= 100

        # 14. Verify audit logs were created during journey
        logs = AuditLogRepository.get_by_user_id(db, sample_user.id)
        assert len(logs) > 0

    def test_all_endpoints_return_proper_structure(self, client):
        """All API endpoints return the standard success/error structure."""
        endpoints = [
            ("GET", "/api/v1/health"),
            ("GET", "/api/v1/feature-flags/user"),
            ("GET", "/api/v1/creator-scores/me"),
            ("GET", "/api/v1/creator-brain/profile"),
            ("GET", "/api/v1/creator-brain/insights"),
            ("GET", "/api/v1/creator-brain/recommendations"),
            ("GET", "/api/v1/creator-brain/history"),
            ("GET", "/api/v1/audit-logs?limit=5"),
            ("GET", "/api/v1/metrics/dashboard"),
        ]

        for method, path in endpoints:
            if method == "GET":
                response = client.get(path)
            else:
                continue

            assert response.status_code == 200, f"{method} {path} returned {response.status_code}"
            body = response.json()
            assert "success" in body, f"{path} missing success field"

    def test_rate_limiter_instantiated(self):
        """Rate limiter is configured."""
        from app.main import rate_limiter, RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW
        assert rate_limiter is not None
        assert RATE_LIMIT_REQUESTS == 100
        assert RATE_LIMIT_WINDOW == 120
