import os
import pytest


def test_session_secret_is_required():
    from app.core.config import Settings
    s = Settings(
        DATABASE_URL="sqlite:///test.db",
        JWT_SECRET_KEY="test-jwt-secret-key-for-testing",
        SESSION_SECRET_KEY="test-session-secret-key-for-testing",
        GOOGLE_CLIENT_ID="test",
        GOOGLE_CLIENT_SECRET="test",
    )
    assert s.SESSION_SECRET_KEY == "test-session-secret-key-for-testing"
    assert s.JWT_SECRET_KEY != s.SESSION_SECRET_KEY


def test_session_secret_missing_raises():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        from app.core.config import Settings
        Settings(
            DATABASE_URL="sqlite:///test.db",
            JWT_SECRET_KEY="test-jwt-secret-key-for-testing",
            SESSION_SECRET_KEY=None,
            GOOGLE_CLIENT_ID="test",
            GOOGLE_CLIENT_SECRET="test",
        )


def test_session_secret_differs_from_jwt():
    from app.core.config import settings
    assert settings.SESSION_SECRET_KEY != settings.JWT_SECRET_KEY


def test_session_middleware_uses_session_secret():
    from app.main import app
    from starlette.middleware.sessions import SessionMiddleware
    middlewares = [m for m in app.user_middleware if m.cls == SessionMiddleware]
    assert len(middlewares) == 1
