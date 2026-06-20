from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logger import logger

from .base import LLMProvider


class OpenCodeProvider(LLMProvider):

    def __init__(self):
        self._api_key = settings.OPENCODE_API_KEY
        self._base_url = settings.OPENCODE_BASE_URL
        self._model = settings.OPENCODE_MODEL

        if not self._api_key:
            logger.warning(
                "OPENCODE_API_KEY is not set. LLM calls will fail."
            )

    async def generate(self, prompt: str) -> str:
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

        return response.choices[0].message.content.strip()
