import pytest
from app.models.llm_usage_log import LLMUsageLog
from app.repositories.llm_usage_log_repository import LLMUsageLogRepository


def test_create_llm_usage_log(db, sample_user):
    log = LLMUsageLogRepository.create(
        db,
        user_id=sample_user.id,
        provider="gemini",
        model="gemini-2.0-flash",
        task_type="insight_generation",
        tokens_input=100,
        tokens_output=200,
        latency_ms=1500,
        success=True,
    )

    assert log.id is not None
    assert log.provider == "gemini"
    assert log.model == "gemini-2.0-flash"
    assert log.task_type == "insight_generation"
    assert log.tokens_input == 100
    assert log.tokens_output == 200
    assert log.latency_ms == 1500
    assert log.success is True
    assert log.error is None
    assert log.created_at is not None


def test_create_failed_usage_log(db, sample_user):
    log = LLMUsageLogRepository.create(
        db,
        user_id=sample_user.id,
        provider="nvidia",
        model="deepseek-v4-pro",
        task_type="recommendation_generation",
        success=False,
        error="API key not configured",
    )

    assert log.success is False
    assert log.error == "API key not configured"
    assert log.tokens_input == 0
    assert log.tokens_output == 0


def test_get_by_user_id(db, sample_user):
    LLMUsageLogRepository.create(
        db, user_id=sample_user.id, provider="gemini",
        model="gemini-2.0-flash", task_type="insight_generation",
    )
    LLMUsageLogRepository.create(
        db, user_id=sample_user.id, provider="grok",
        model="grok-1", task_type="recommendation_generation",
    )

    logs = LLMUsageLogRepository.get_by_user_id(db, sample_user.id)
    assert len(logs) == 2


def test_empty_logs_for_user(db, sample_user):
    logs = LLMUsageLogRepository.get_by_user_id(db, 999)
    assert len(logs) == 0


def test_log_without_user_id(db):
    log = LLMUsageLogRepository.create(
        db,
        user_id=None,
        provider="gemini",
        model="gemini-2.0-flash",
        task_type="insight_generation",
        success=True,
    )

    assert log.id is not None
    assert log.user_id is None


def test_get_stats_by_provider(db, sample_user):
    LLMUsageLogRepository.create(
        db, user_id=sample_user.id, provider="gemini",
        model="gemini-2.0-flash", task_type="insight_generation",
        tokens_input=50, tokens_output=100, latency_ms=500, success=True,
    )
    LLMUsageLogRepository.create(
        db, user_id=sample_user.id, provider="gemini",
        model="gemini-2.0-flash", task_type="insight_generation",
        tokens_input=30, tokens_output=80, latency_ms=300, success=True,
    )

    stats = LLMUsageLogRepository.get_stats_by_provider(db)
    assert len(stats) > 0

    gemini_stats = [s for s in stats if s["provider"] == "gemini"]
    assert len(gemini_stats) > 0
    assert gemini_stats[0]["total_calls"] >= 2
