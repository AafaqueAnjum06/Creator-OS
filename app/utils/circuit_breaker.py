import threading
import time

from app.core.config import settings


class CircuitBreakerState:
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self, name: str, threshold: int | None = None, timeout: int | None = None):
        self._name = name
        self._threshold = threshold or settings.LLM_CIRCUIT_BREAKER_THRESHOLD
        self._timeout = timeout or settings.LLM_CIRCUIT_BREAKER_TIMEOUT
        self._state = CircuitBreakerState.CLOSED
        self._failure_count = 0
        self._last_failure_time = 0.0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == CircuitBreakerState.OPEN:
                if time.time() - self._last_failure_time >= self._timeout:
                    self._state = CircuitBreakerState.HALF_OPEN
            return self._state

    def allow_request(self) -> bool:
        return self.state != CircuitBreakerState.OPEN

    def record_success(self):
        with self._lock:
            self._failure_count = 0
            self._state = CircuitBreakerState.CLOSED

    def record_failure(self):
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            if self._failure_count >= self._threshold:
                self._state = CircuitBreakerState.OPEN


_circuit_breakers: dict[str, CircuitBreaker] = {}
_cb_lock = threading.Lock()


def get_circuit_breaker(name: str) -> CircuitBreaker:
    with _cb_lock:
        if name not in _circuit_breakers:
            _circuit_breakers[name] = CircuitBreaker(name)
        return _circuit_breakers[name]
