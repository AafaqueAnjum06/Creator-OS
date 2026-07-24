import time

import httpx
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logger import logger
from app.schemas.llm import LLMResult

from .base import LLMProvider

_LLM_TIMEOUT = httpx.Timeout(60.0, connect=10.0)
_LLM_MAX_RETRIES = 2


class NemotronUltraProvider(LLMProvider):

    def __init__(self):
        self._api_key = settings.NEMOTRON_API_KEY or settings.NVIDIA_API_KEY
        self._base_url = settings.NEMOTRON_BASE_URL or settings.NVIDIA_BASE_URL
        self._model = settings.NEMOTRON_MODEL
        self._provider_name = "nemotron"

        if not self._api_key:
            logger.warning(
                "NEMOTRON_API_KEY / NVIDIA_API_KEY is not set. LLM calls will fail."
            )

    async def generate(self, prompt: str) -> LLMResult:
        if not self._api_key:
            raise ValueError("Nemotron API key is not configured")

        start = time.monotonic()

        client = AsyncOpenAI(
            api_key=self._api_key,
            base_url=self._base_url,
            timeout=_LLM_TIMEOUT,
            max_retries=_LLM_MAX_RETRIES,
        )

        try:
            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert YouTube creator growth strategist."
                        ),
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1500,
            )

            latency_ms = int((time.monotonic() - start) * 1000)

            content = response.choices[0].message.content

            if not content or not content.strip():
                raise ValueError("Nemotron returned an empty response")

            usage = response.usage
            tokens_input = usage.prompt_tokens if usage else 0
            tokens_output = usage.completion_tokens if usage else 0

            return LLMResult(
                provider=self._provider_name,
                model=self._model,
                content=content.strip(),
                tokens_input=tokens_input,
                tokens_output=tokens_output,
                latency_ms=latency_ms,
            )
        finally:
            await client.close()
