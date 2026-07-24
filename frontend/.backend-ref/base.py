from abc import ABC, abstractmethod

from app.schemas.llm import LLMResult


class LLMProvider(ABC):

    @abstractmethod
    async def generate(self, prompt: str) -> LLMResult:
        ...
