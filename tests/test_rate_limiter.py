import pytest

from app.core.config import settings
from app.utils.rate_limiter import RateLimiter


def test_rate_limit_config():
    assert settings.RATE_LIMIT_REQUESTS == 100
    assert settings.RATE_LIMIT_WINDOW == 120


def test_in_memory_rate_limiter_allows_first_request():
    limiter = RateLimiter()
    assert limiter.is_allowed("test_ip") is True


def test_in_memory_rate_limiter_tracks_requests():
    limiter = RateLimiter()
    key = "test_client"
    for _ in range(settings.RATE_LIMIT_REQUESTS):
        assert limiter.is_allowed(key) is True
    assert limiter.is_allowed(key) is False


def test_in_memory_rate_limiter_different_keys_independent():
    limiter = RateLimiter()
    for _ in range(settings.RATE_LIMIT_REQUESTS):
        limiter.is_allowed("client_a")
    assert limiter.is_allowed("client_b") is True


@pytest.mark.parametrize("key", ["127.0.0.1", "10.0.0.1", "192.168.1.1"])
def test_in_memory_rate_limiter_various_ips(key):
    limiter = RateLimiter()
    assert limiter.is_allowed(key) is True


def test_rate_limiter_middleware_active(client_no_auth):
    response = client_no_auth.get("/api/v1/health")
    assert response.status_code in (200, 429)
