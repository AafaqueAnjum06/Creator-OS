import time

from app.core.config import settings


class RateLimiter:
    def __init__(self):
        self._requests: dict[str, list[float]] = {}

    def close(self):
        pass

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        cutoff = now - settings.RATE_LIMIT_WINDOW
        timestamps = self._requests.get(key, [])
        timestamps = [t for t in timestamps if t > cutoff]
        if len(timestamps) >= settings.RATE_LIMIT_REQUESTS:
            return False
        timestamps.append(now)
        self._requests[key] = timestamps
        return True
