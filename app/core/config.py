from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str

    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str

    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: str = ""
    BACKEND_URL: str = "http://localhost:8000"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    SESSION_SECRET_KEY: str

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    SECURE_COOKIES: bool = True

    OPENCODE_API_KEY: str | None = None
    OPENCODE_BASE_URL: str | None = None
    OPENCODE_MODEL: str = "deepseek-v4-flash"

    NEMOTRON_API_KEY: str | None = None
    NEMOTRON_BASE_URL: str | None = None
    NEMOTRON_MODEL: str = "nvidia/nemotron-3-ultra-550b-a55b"

    NVIDIA_API_KEY: str | None = None
    NVIDIA_BASE_URL: str | None = None
    NVIDIA_MODEL: str = "deepseek-v4-pro"

    GROK_API_KEY: str | None = None
    GROK_BASE_URL: str | None = None
    GROK_MODEL: str | None = None

    GOOGLE_TOKEN_ENCRYPTION_KEY: str = ""

    SENTRY_DSN: str | None = None

    VIDEO_INTELLIGENCE_EXTRACTION_LIMIT: int = 50
    ADMIN_USER_IDS: str = ""

    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 120

    PIPELINE_MAX_CONCURRENT_VIDEOS: int = 5
    PIPELINE_VIDEO_BATCH_SIZE: int = 5
    LLM_CACHE_TTL_SECONDS: int = 604800
    LLM_CACHE_ENABLED: bool = True
    LLM_ADAPTIVE_CONCURRENCY: bool = True
    LLM_CIRCUIT_BREAKER_THRESHOLD: int = 5
    LLM_CIRCUIT_BREAKER_TIMEOUT: int = 300

    YT_TRANSCRIPT_PROXY_URL: str | None = None
    YT_TRANSCRIPT_WEBSHARE_USERNAME: str | None = None
    YT_TRANSCRIPT_WEBSHARE_PASSWORD: str | None = None
    YT_TRANSCRIPT_RATE_LIMIT_SECONDS: float = 2.0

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

    @property
    def cors_origins(self) -> list[str]:
        origins = [self.FRONTEND_URL]
        if self.CORS_ORIGINS:
            origins.extend([o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()])
        return origins

    @property
    def cors_origin_regex(self) -> str | None:
        return r"https://.*\.vercel\.app$"


settings = Settings()
