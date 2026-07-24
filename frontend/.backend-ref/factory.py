from app.core.config import settings
from app.core.logger import logger

from .base import LLMProvider
from .gemini_provider import GeminiProvider
from .nvidia_provider import NvidiaProvider
from .grok_provider import GrokProvider
from .router import LLMRouter


def get_llm() -> LLMRouter:
    providers: list[LLMProvider] = []

    if settings.GEMINI_API_KEY:
        logger.info("Adding Gemini LLM provider (model=%s)", settings.GEMINI_MODEL)
        providers.append(GeminiProvider())

    if settings.NVIDIA_API_KEY:
        logger.info("Adding NVIDIA LLM provider (model=%s)", settings.NVIDIA_MODEL)
        providers.append(NvidiaProvider())

    if settings.GROK_API_KEY:
        logger.info("Adding Grok LLM provider (model=%s)", settings.GROK_MODEL)
        providers.append(GrokProvider())

    if not providers:
        logger.warning("No LLM API keys configured. LLM calls will fail.")

    return LLMRouter(providers)
