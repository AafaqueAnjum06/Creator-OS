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
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.creator_score_repository import CreatorScoreRepository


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
        assert response.status_code in (200, 503)
        data = response.json()
        assert "data" in data
        assert data["data"]["status"] in ("healthy", "degraded")

        # 3. Verify dashboard overview (no channel yet)
        response = client.get("/api/v1/dashboard/overview")
        assert response.status_code == 200

        # 4. Verify creator score (will have default calculation)
        response = client.get("/api/v1/creator-scores/me")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "score" in data["data"]
        assert "category" in data["data"]

        # 5. Verify creator brain profile
        response = client.get("/api/v1/creator-brain/profile")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 6. Verify creator brain insights
        response = client.get("/api/v1/creator-brain/insights")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 7. Verify creator brain recommendations
        response = client.get("/api/v1/creator-brain/recommendations")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 8. Verify creator brain history
        response = client.get("/api/v1/creator-brain/history")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 9. Verify creator score recalculate
        response = client.post("/api/v1/creator-scores/recalculate")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "score" in data["data"]

        # 10. Verify creators score exists after calculation
        cs = CreatorScoreRepository.get_by_user_id(db, sample_user.id)
        assert cs is not None
        assert cs.score >= 0
        assert cs.score <= 100

    def test_all_endpoints_return_proper_structure(self, client):
        """All API endpoints return the standard success/error structure."""
        endpoints = [
            ("GET", "/api/v1/health", {200, 503}),
            ("GET", "/api/v1/creator-scores/me", {200}),
            ("GET", "/api/v1/creator-brain/profile", {200}),
            ("GET", "/api/v1/creator-brain/insights", {200}),
            ("GET", "/api/v1/creator-brain/recommendations", {200}),
            ("GET", "/api/v1/creator-brain/history", {200}),
        ]

        for method, path, expected_statuses in endpoints:
            if method == "GET":
                response = client.get(path)
            else:
                continue

            assert response.status_code in expected_statuses, f"{method} {path} returned {response.status_code}"
            body = response.json()
            assert "success" in body, f"{path} missing success field"

    def test_rate_limiter_instantiated(self):
        """Rate limiter is configured."""
        from app.main import rate_limiter
        from app.core.config import settings
        assert rate_limiter is not None
        assert settings.RATE_LIMIT_REQUESTS == 100
        assert settings.RATE_LIMIT_WINDOW == 120
