from app.core.config import settings
from app.core.logger import logger
from app.utils.test_mode import is_test_mode

from .base import LLMProvider
from .grok_provider import GrokProvider
from .mock_provider import MockLLMProvider
from .nemotron_provider import NemotronUltraProvider
from .nvidia_provider import NvidiaProvider
from .router import LLMRouter


def get_llm() -> LLMRouter:
    if is_test_mode():
        logger.info("TEST_MODE enabled: using MockLLMProvider for deterministic responses")
        return LLMRouter([MockLLMProvider()])

    providers: list[LLMProvider] = []

    api_key = settings.NEMOTRON_API_KEY or settings.NVIDIA_API_KEY

    if api_key:
        logger.info("Adding Nemotron 3 Ultra LLM provider (model=%s)", settings.NEMOTRON_MODEL)
        providers.append(NemotronUltraProvider())

        logger.info("Adding NVIDIA DeepSeek v4 Pro LLM provider (model=%s)", settings.NVIDIA_MODEL)
        providers.append(NvidiaProvider())

    if settings.GROK_API_KEY:
        logger.info("Adding Grok LLM provider (model=%s)", settings.GROK_MODEL)
        providers.append(GrokProvider())

    if not providers:
        logger.warning("No LLM API keys configured. LLM calls will fail.")

    return LLMRouter(providers)
