import pytest


def test_health_check_healthy(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["status"] == "healthy"
    assert data["data"]["database"] == "connected"


def test_health_check_unhealthy(client, db, monkeypatch):
    def mock_execute(*args, **kwargs):
        raise Exception("Database unavailable")
    
    monkeypatch.setattr(db, "execute", mock_execute)
    
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    data = response.json()
    assert data["success"] is False
    assert "error" in data
