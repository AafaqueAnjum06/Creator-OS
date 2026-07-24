import json

from app.core.logger import logger
from app.schemas.llm import LLMResult
from app.utils.test_mode import get_deterministic_response
from .base import LLMProvider


PROMPT_TYPE_MAP: dict[str, str] = {
    "insight": "insights",
    "recommendation": "recommendations",
    "score": "scores",
    "growth_analysis": "growth_analysis",
    "content_ideas": "content_ideas",
    "summary": "summary",
}


def _detect_response_type(prompt: str) -> str:
    lower = prompt.lower()
    if "recommendation" in lower:
        return "recommendations"
    if "insight" in lower:
        return "insights"
    if "score" in lower or "health" in lower:
        return "scores"
    if "growth" in lower:
        return "growth_analysis"
    if "idea" in lower:
        return "content_ideas"
    if "summary" in lower:
        return "summary"
    return "insights"


class MockLLMProvider(LLMProvider):

    def __init__(self) -> None:
        logger.info("MockLLMProvider initialized for TEST_MODE")

    async def generate(self, prompt: str) -> LLMResult:
        response_type = _detect_response_type(prompt)
        logger.info(
            "MockLLMProvider generating deterministic response for type=%s",
            response_type,
        )

        data = get_deterministic_response(prompt, response_type)

        json_content = json.dumps(data, indent=2)

        return LLMResult(
            provider="mock",
            model="deterministic-v1",
            content=json_content,
            tokens_input=len(prompt.split()),
            tokens_output=len(json_content.split()),
            latency_ms=5,
        )
