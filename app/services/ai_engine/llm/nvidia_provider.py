from openai import AsyncOpenAI

from app.core.config import settings
from app.core.logger import logger

from .base import LLMProvider


class NvidiaProvider(LLMProvider):

    def __init__(self):
        self._api_key = settings.NVIDIA_API_KEY
        self._base_url = settings.NVIDIA_BASE_URL
        self._model = settings.NVIDIA_MODEL

        if not self._api_key:
            logger.warning(
                "NVIDIA_API_KEY is not set. LLM calls will fail."
            )

    async def generate(self, prompt: str) -> str:
        if not self._api_key:
            raise ValueError("NVIDIA_API_KEY is not configured")

        client = AsyncOpenAI(
            api_key=self._api_key,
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

        content = response.choices[0].message.content

        if not content or not content.strip():
            raise ValueError("NVIDIA returned an empty response")

        return content.strip()
