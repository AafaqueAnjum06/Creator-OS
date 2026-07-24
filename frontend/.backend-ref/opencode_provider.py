import time

from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logger import logger
from app.schemas.llm import LLMResult

from .base import LLMProvider


class OpenCodeProvider(LLMProvider):

    def __init__(self):
        self._api_key = settings.OPENCODE_API_KEY
        self._base_url = settings.OPENCODE_BASE_URL
        self._model = settings.OPENCODE_MODEL
        self._provider_name = "opencode"

        if not self._api_key:
            logger.warning(
                "OPENCODE_API_KEY is not set. LLM calls will fail."
            )

    async def generate(self, prompt: str) -> LLMResult:
        start = time.monotonic()

        client = AsyncOpenAI(
            api_key=self._api_key or "",
            base_url=self._base_url,
        )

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

        content = response.choices[0].message.content.strip()

        usage = response.usage
        tokens_input = usage.prompt_tokens if usage else 0
        tokens_output = usage.completion_tokens if usage else 0

        return LLMResult(
            provider=self._provider_name,
            model=self._model,
            content=content,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            latency_ms=latency_ms,
        )
