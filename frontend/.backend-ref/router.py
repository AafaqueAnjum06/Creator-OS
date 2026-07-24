from app.core.logger import logger
from app.schemas.llm import LLMResult
from .base import LLMProvider


class LLMRouter:

    def __init__(self, providers: list[LLMProvider]):
        self._providers = providers

    async def generate(self, prompt: str) -> LLMResult:
        if not self._providers:
            raise ValueError("No LLM providers configured")

        for provider in self._providers:
            provider_name = type(provider).__name__
            try:
                logger.info("Trying %s", provider_name)
                result = await provider.generate(prompt)
                if result.content and result.content.strip():
                    logger.info(
                        "%s success (%d tokens, %dms)",
                        provider_name,
                        result.tokens_input + result.tokens_output,
                        result.latency_ms,
                    )
                    return result
                logger.warning("%s returned empty response", provider_name)
            except Exception as e:
                logger.warning("%s failed: %s", provider_name, str(e))
                continue

        raise ValueError("All LLM providers failed")
