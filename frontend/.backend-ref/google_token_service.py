from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from app.core.config import settings
from app.utils.retry import retry_with_backoff


class GoogleTokenService:

    @staticmethod
    @retry_with_backoff(
        max_retries=3,
        exceptions=(Exception,)
    )
    def refresh_access_token(
        refresh_token: str
    ) -> str:

        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
        )

        credentials.refresh(Request())

        return credentials.token
