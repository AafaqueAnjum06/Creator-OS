from app.repositories.creator_analysis_run_repository import (
    CreatorAnalysisRunRepository,
)
from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository


def test_creates_analysis_run(db, sample_user):
    run = CreatorAnalysisRunRepository.create(
        db,
        user_id=sample_user.id,
        provider="llm",
        model="gemini-2.0-flash",
        analysis_type="full",
        videos_analyzed=5,
        insights_count=3,
        recommendations_count=2,
        summary="Test analysis",
    )
    db.flush()

    assert run.id is not None
    assert run.provider == "llm"
    assert run.insights_count == 3
    assert run.recommendations_count == 2


def test_keeps_previous_history(db, sample_user):
    run1 = CreatorAnalysisRunRepository.create(
        db, user_id=sample_user.id,
        provider="deterministic", model="rule-engine",
        insights_count=2, recommendations_count=1,
    )
    db.flush()

    run2 = CreatorAnalysisRunRepository.create(
        db, user_id=sample_user.id,
        provider="llm", model="gemini-2.0-flash",
        insights_count=3, recommendations_count=2,
    )
    db.flush()

    runs = CreatorAnalysisRunRepository.get_by_user_id(db, sample_user.id)
    assert len(runs) == 2
    assert runs[0].id == run2.id  # most recent first
    assert runs[1].id == run1.id


def test_insights_keep_history(db, sample_user):
    insight1 = AIInsightRepository.create(
        db, user_id=sample_user.id,
        insight_type="performance",
        title="Test 1", description="Desc",
    )
    db.flush()

    insight2 = AIInsightRepository.create(
        db, user_id=sample_user.id,
        insight_type="performance",
        title="Test 2", description="Desc",
    )
    db.flush()

    all_insights = AIInsightRepository.get_by_user_id(db, sample_user.id)
    assert len(all_insights) >= 2


def test_recommendations_keep_history(db, sample_user):
    rec1 = RecommendationRepository.create(
        db, user_id=sample_user.id,
        recommendation_type="content",
        content="Test rec 1",
    )
    db.flush()

    rec2 = RecommendationRepository.create(
        db, user_id=sample_user.id,
        recommendation_type="upload",
        content="Test rec 2",
    )
    db.flush()

    all_recs = RecommendationRepository.get_by_user_id(db, sample_user.id)
    assert len(all_recs) >= 2


def test_user_isolation_analysis_runs(db, sample_user):
    run = CreatorAnalysisRunRepository.create(
        db, user_id=sample_user.id,
        provider="llm", model="test",
    )
    db.flush()

    other_runs = CreatorAnalysisRunRepository.get_by_user_id(db, 9999)
    assert len(other_runs) == 0
