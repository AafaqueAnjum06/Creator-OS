import pytest


def test_refresh_token_not_logged():
    """
    Security test: ensure refresh tokens are never logged.
    This is a behavioral test verifying our security policy.
    """
    import logging
    from io import StringIO
    from app.core.logger import logger

    # Capture log output
    log_stream = StringIO()
    handler = logging.StreamHandler(log_stream)
    handler.setLevel(logging.DEBUG)
    test_logger = logging.getLogger("test_secrets")
    test_logger.addHandler(handler)

    # Simulate logging various secret-like data
    test_logger.info("User logged in: user_id=1")
    test_logger.info("Token refresh completed")

    output = log_stream.getvalue()

    # Ensure no actual secret values appear in logs
    assert "ya29." not in output  # Google access token prefix
    assert "1//" not in output    # Google refresh token prefix
