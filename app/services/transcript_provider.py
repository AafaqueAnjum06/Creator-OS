import time

from app.core.config import settings
from app.core.logger import logger


class TranscriptProvider:
    _instance = None
    _last_request_time = 0.0

    @classmethod
    def get_instance(cls) -> "TranscriptProvider":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _build_proxy_config(self):
        ws_user = settings.YT_TRANSCRIPT_WEBSHARE_USERNAME
        ws_pass = settings.YT_TRANSCRIPT_WEBSHARE_PASSWORD
        if ws_user and ws_pass:
            from youtube_transcript_api.proxies import WebshareProxyConfig
            logger.info("TranscriptProvider: using Webshare rotating residential proxies")
            return WebshareProxyConfig(
                proxy_username=ws_user,
                proxy_password=ws_pass,
                retries_when_blocked=10,
            )

        proxy_url = settings.YT_TRANSCRIPT_PROXY_URL
        if proxy_url:
            from youtube_transcript_api.proxies import GenericProxyConfig
            logger.info("TranscriptProvider: using proxy %s", proxy_url)
            return GenericProxyConfig(http_url=proxy_url, https_url=proxy_url)

        return None

    def _rate_limit(self):
        min_interval = settings.YT_TRANSCRIPT_RATE_LIMIT_SECONDS
        elapsed = time.time() - self._last_request_time
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self._last_request_time = time.time()

    def get_transcript(self, youtube_video_id: str) -> str | None:
        if youtube_video_id.startswith("demo_"):
            logger.info("TranscriptProvider: skipping demo video_id=%s", youtube_video_id)
            return None

        self._rate_limit()

        try:
            from youtube_transcript_api import YouTubeTranscriptApi

            proxy_config = self._build_proxy_config()
            api = YouTubeTranscriptApi(proxy_config=proxy_config)
            fetched = api.fetch(
                youtube_video_id,
                languages=["en", "es", "fr", "de", "pt", "ja", "ko", "zh-Hans", "ar", "ru"],
            )
            snippets = [s.text for s in fetched if hasattr(s, "text")]
            if not snippets:
                logger.info("TranscriptProvider: empty transcript for video_id=%s", youtube_video_id)
                return None

            text = " ".join(snippets)

            MAX_TRANSCRIPT_LENGTH = 15000
            if len(text) > MAX_TRANSCRIPT_LENGTH:
                text = text[:MAX_TRANSCRIPT_LENGTH]
                last_space = text.rfind(" ")
                if last_space > 0:
                    text = text[:last_space]

            logger.info(
                "TranscriptProvider: fetched transcript for video_id=%s (%d chars)",
                youtube_video_id, len(text),
            )
            return text

        except ImportError:
            logger.warning("TranscriptProvider: youtube_transcript_api not installed")
            return None
        except Exception as e:
            logger.info(
                "TranscriptProvider: no transcript available for video_id=%s: %s",
                youtube_video_id, str(e),
            )
            return None
