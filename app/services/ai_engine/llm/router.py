from app.core.logger import logger
from .base import LLMProvider


class LLMRouter:

    def __init__(self, providers: list[LLMProvider]):
        self._providers = providers

    async def generate(self, prompt: str) -> str:
        if not self._providers:
            raise ValueError("No LLM providers configured")

        for provider in self._providers:
            provider_name = type(provider).__name__
            try:
                logger.info("Trying %s", provider_name)
                response = await provider.generate(prompt)
                if response and response.strip():
                    logger.info("%s success", provider_name)
                    return response
                logger.warning("%s returned empty response", provider_name)
            except Exception as e:
                logger.warning("%s failed: %s", provider_name, str(e))
                continue

        raise ValueError("All LLM providers failed")
