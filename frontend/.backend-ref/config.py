from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str

    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    SESSION_SECRET_KEY: str | None = None

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    SECURE_COOKIES: bool = False

    OPENAI_API_KEY: str | None = None

    LLM_PROVIDER: str = "opencode"
    OPENCODE_API_KEY: str | None = None
    OPENCODE_BASE_URL: str | None = None
    OPENCODE_MODEL: str = "deepseek-v4-flash"

    GEMINI_API_KEY: str | None = None
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    GEMINI_MODEL: str = "gemini-2.0-flash"

    NVIDIA_API_KEY: str | None = None
    NVIDIA_BASE_URL: str | None = None
    NVIDIA_MODEL: str = "deepseek-v4-pro"

    GROK_API_KEY: str | None = None
    GROK_BASE_URL: str | None = None
    GROK_MODEL: str | None = None

    SENTRY_DSN: str | None = None
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

    def __init__(self, **values):
        super().__init__(**values)
        if not self.JWT_SECRET_KEY:
            raise RuntimeError(
                "JWT_SECRET_KEY is not configured. "
                "Set it in your .env file."
            )
        if not self.DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL is not configured. "
                "Set it in your .env file."
            )
        if not self.GOOGLE_CLIENT_ID:
            raise RuntimeError(
                "GOOGLE_CLIENT_ID is not configured. "
                "Set it in your .env file."
            )
        if not self.GOOGLE_CLIENT_SECRET:
            raise RuntimeError(
                "GOOGLE_CLIENT_SECRET is not configured. "
                "Set it in your .env file."
            )

    @property
    def GOOGLE_REDIRECT_URI(self) -> str:
        return f"{self.BACKEND_URL}/api/v1/auth/callback"


settings = Settings()
