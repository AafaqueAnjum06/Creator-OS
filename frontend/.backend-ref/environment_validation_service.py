"""
Startup validation service for production configuration.

Fails fast if critical environment variables or configurations are missing/invalid.
"""

import sys
import os
from urllib.parse import urlparse

from app.core.config import settings
from app.core.logger import logger


class EnvironmentValidationService:
    REQUIRED_VARS = [
        "JWT_SECRET_KEY",
        "DATABASE_URL",
        "GOOGLE_CLIENT_ID",
        "GOOGLE_CLIENT_SECRET",
    ]

    PRODUCTION_VARS = [
        "REDIS_URL",
        "CELERY_BROKER_URL",
        "CELERY_RESULT_BACKEND",
    ]

    @staticmethod
    def validate_all() -> None:
        if os.getenv("TESTING", "").lower() in ("1", "true", "yes"):
            logger.info("Skipping environment validation (TESTING mode)")
            return

        errors = []

        errors.extend(EnvironmentValidationService._check_required_vars())
        errors.extend(EnvironmentValidationService._check_jwt_secret())
        errors.extend(EnvironmentValidationService._check_database_url())
        errors.extend(EnvironmentValidationService._check_redis_url())
        errors.extend(EnvironmentValidationService._check_oauth_credentials())
        errors.extend(EnvironmentValidationService._check_sentry())
        if settings.SECURE_COOKIES:
            errors.extend(EnvironmentValidationService._check_production_vars())

        if errors:
            for error in errors:
                logger.error("Startup validation failed: %s", error)
            print("\n*** STARTUP VALIDATION FAILED ***", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            print("\nFix the above issues and restart.\n", file=sys.stderr)
            sys.exit(1)

        logger.info("Environment validation passed successfully")

    @staticmethod
    def _check_required_vars() -> list[str]:
        errors = []
        for var in EnvironmentValidationService.REQUIRED_VARS:
            value = getattr(settings, var, None)
            if not value:
                errors.append(
                    f"Missing required environment variable: {var}"
                )
        return errors

    @staticmethod
    def _check_jwt_secret() -> list[str]:
        errors = []
        secret = settings.JWT_SECRET_KEY
        if secret and len(secret) < 16:
            errors.append(
                "JWT_SECRET_KEY is too short (minimum 16 characters recommended)"
            )
        if secret and secret in ("your-secret-key-change-in-production", "change-me"):
            errors.append("JWT_SECRET_KEY is set to an insecure default value")
        return errors

    @staticmethod
    def _check_database_url() -> list[str]:
        errors = []
        url = settings.DATABASE_URL
        if not url:
            return errors
        if url.startswith("sqlite"):
            errors.append(
                "DATABASE_URL uses SQLite. Production requires PostgreSQL."
            )
        if not url.startswith(("postgresql://", "postgresql+psycopg2://")):
            errors.append(
                "DATABASE_URL must be a PostgreSQL connection string"
            )
        try:
            parsed = urlparse(url.replace("+psycopg2", "").replace("+psycopg", ""))
            if not parsed.hostname or not parsed.path[1:]:
                errors.append("DATABASE_URL is malformed")
        except Exception as e:
            errors.append(f"DATABASE_URL parse error: {e}")
        return errors

    @staticmethod
    def _check_redis_url() -> list[str]:
        errors = []
        for var in ("REDIS_URL", "CELERY_BROKER_URL", "CELERY_RESULT_BACKEND"):
            value = getattr(settings, var, None)
            if value and not value.startswith("redis://"):
                errors.append(f"{var} must start with redis://")
        return errors

    @staticmethod
    def _check_oauth_credentials() -> list[str]:
        errors = []
        if settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_ID in (
            "your-client-id", "change-me",
        ):
            errors.append("GOOGLE_CLIENT_ID is set to a placeholder value")
        if settings.GOOGLE_CLIENT_SECRET and settings.GOOGLE_CLIENT_SECRET in (
            "your-client-secret", "change-me",
        ):
            errors.append("GOOGLE_CLIENT_SECRET is set to a placeholder value")
        return errors

    @staticmethod
    def _check_sentry() -> list[str]:
        errors = []
        if settings.SENTRY_DSN and not settings.SENTRY_DSN.startswith(
            ("https://", "http://")
        ):
            errors.append("SENTRY_DSN format appears invalid")
        return errors

    @staticmethod
    def _check_production_vars() -> list[str]:
        errors = []
        for var in EnvironmentValidationService.PRODUCTION_VARS:
            value = getattr(settings, var, None)
            if not value:
                errors.append(
                    f"Missing production environment variable: {var}"
                )
        return errors
