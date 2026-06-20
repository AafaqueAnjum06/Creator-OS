import time
import functools
from typing import Type, Tuple

from app.core.logger import logger


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
):
    """
    Retry decorator with exponential backoff.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay in seconds.
        max_delay: Maximum delay in seconds.
        exceptions: Tuple of exception types to catch and retry on.
    """

    def decorator(func):

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)

                except exceptions as e:
                    last_exception = e

                    if attempt == max_retries:
                        logger.error(
                            "Retry exhausted for %s after %d attempts: %s",
                            func.__name__, max_retries + 1, str(e)
                        )
                        raise

                    delay = min(
                        base_delay * (2 ** attempt),
                        max_delay
                    )

                    logger.warning(
                        "Retry attempt %d/%d for %s in %.1fs: %s",
                        attempt + 1, max_retries,
                        func.__name__, delay, str(e)
                    )

                    time.sleep(delay)

            raise last_exception

        return wrapper

    return decorator
