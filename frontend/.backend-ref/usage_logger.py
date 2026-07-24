from sqlalchemy.orm import Session

from app.repositories.llm_usage_log_repository import LLMUsageLogRepository
from app.schemas.llm import LLMResult


def log_llm_usage(
    db: Session,
    *,
    user_id: int | None = None,
    result: LLMResult | None = None,
    task_type: str = "unknown",
    success: bool = True,
    error: str | None = None,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> None:
    LLMUsageLogRepository.create(
        db,
        user_id=user_id,
        provider=provider_override or (result.provider if result else "unknown"),
        model=model_override or (result.model if result else "unknown"),
        task_type=task_type,
        tokens_input=result.tokens_input if result else 0,
        tokens_output=result.tokens_output if result else 0,
        latency_ms=result.latency_ms if result else 0,
        success=success,
        error=error,
    )
