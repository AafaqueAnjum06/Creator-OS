import time
import pytest

from app.utils.circuit_breaker import CircuitBreaker


def test_circuit_breaker_starts_closed():
    cb = CircuitBreaker("test", threshold=3, timeout=1)
    assert cb.allow_request() is True
    assert cb.state == "closed"


def test_circuit_breaker_opens_after_threshold():
    cb = CircuitBreaker("test", threshold=3, timeout=60)
    for _ in range(3):
        cb.record_failure()
    assert cb.allow_request() is False
    assert cb.state == "open"


def test_circuit_breaker_allows_below_threshold():
    cb = CircuitBreaker("test", threshold=3, timeout=60)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is True
    assert cb.state == "closed"


def test_circuit_breaker_resets_on_success():
    cb = CircuitBreaker("test", threshold=2, timeout=60)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is False
    cb.record_success()
    assert cb.allow_request() is True
    assert cb.state == "closed"


def test_circuit_breaker_half_open_after_timeout():
    cb = CircuitBreaker("test", threshold=2, timeout=0.1)
    cb.record_failure()
    cb.record_failure()
    assert cb.allow_request() is False
    time.sleep(0.15)
    assert cb.allow_request() is True
    assert cb.state == "half_open"


def test_circuit_breaker_uses_defaults_from_settings():
    cb = CircuitBreaker("test")
    assert cb._threshold > 0
    assert cb._timeout > 0
