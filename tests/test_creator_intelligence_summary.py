import pytest

from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.models.creator_intelligence_summary import CreatorIntelligenceSummary
from app.repositories.creator_profile_intelligence_repository import (
    CreatorProfileIntelligenceRepository,
)
from app.repositories.creator_intelligence_summary_repository import (
    CreatorIntelligenceSummaryRepository,
)
from app.services.creator_intelligence_summary_service import (
    CreatorIntelligenceSummaryService,
    _compute_profile_hash,
)


SAMPLE_PROFILE_DATA = {
    "audience": {
        "description": "Audience insights from 3 pattern(s)",
        "top_difficulty_levels": ["beginner"],
        "audience_segments": {"Developers": 1.5},
        "difficulty_distribution": {"beginner": 1.5},
    },
    "content_identity": {
        "description": "Dominant format: tutorial | Style: practical",
        "dominant_formats": ["tutorial"],
        "dominant_styles": ["practical"],
        "topics": ["python"],
    },
    "winning_patterns": [
        {
            "claim": "Tutorial videos outperform other content formats",
            "conditions": {"content_format": "tutorial"},
            "evidence_count": 10,
            "impact_score": 0.65,
            "confidence_score": 0.85,
            "rank_score": 0.5,
        },
    ],
    "losing_patterns": [
        {
            "claim": "Vlog videos underperform compared to other content formats",
            "conditions": {"content_format": "vlog"},
            "evidence_count": 5,
            "impact_score": -0.45,
            "confidence_score": 0.7,
            "rank_score": 0.3,
        },
    ],
    "strengths": [
        "Tutorial videos outperform other content formats",
    ],
    "weaknesses": [
        "Vlog videos underperform compared to other content formats",
    ],
    "strategy_summary": {
        "description": "Tutorial videos outperform other content formats. Focus: tutorial. Audience: beginner level",
        "confidence": 0.85,
        "pattern_count": 1,
    },
    "knowledge_summary": {
        "total_nodes": 4,
        "ranked_nodes": 2,
        "winning_count": 1,
        "losing_count": 1,
        "audience_insights": 0,
        "strategy_insights": 0,
        "structure_insights": 0,
    },
    "version": "1.0",
    "generated_at": "2026-06-30T10:00:00",
}




# ============================================================
# Fixtures
# ============================================================

def _create_profile(db, creator_id, profile_data=None, confidence=0.85):
    if profile_data is None:
        profile_data = SAMPLE_PROFILE_DATA
    return CreatorProfileIntelligenceRepository.upsert(
        db,
        creator_id=creator_id,
        profile_data=profile_data,
        confidence_score=confidence,
        knowledge_count=5,
    )


# ============================================================
# Model Tests
# ============================================================

class TestCreatorIntelligenceSummaryModel:

    def test_create_summary(self, db, sample_user):
        summary = CreatorIntelligenceSummaryRepository.upsert(
            db,
            creator_id=sample_user.id,
            summary_text="Test summary",
            source_profile_version="1.0",
            confidence_score=0.85,
        )
        assert summary.id is not None
        assert summary.creator_id == sample_user.id
        assert summary.summary_text == "Test summary"
        assert summary.source_profile_version == "1.0"
        assert summary.confidence_score == 0.85
        assert summary.summary_version == "1.0"

    def test_unique_creator_id(self, db, sample_user):
        CreatorIntelligenceSummaryRepository.upsert(
            db, creator_id=sample_user.id,
            summary_text="First",
            source_profile_version="1.0",
        )
        CreatorIntelligenceSummaryRepository.upsert(
            db, creator_id=sample_user.id,
            summary_text="Second",
            source_profile_version="1.0",
            confidence_score=0.9,
        )
        summaries = db.query(CreatorIntelligenceSummary).filter(
            CreatorIntelligenceSummary.creator_id == sample_user.id,
        ).all()
        assert len(summaries) == 1
        assert summaries[0].summary_text == "Second"
        assert summaries[0].confidence_score == 0.9

    def test_creator_isolation(self, db, sample_user):
        from app.models.user import User
        user2 = User(
            google_id="test_summary_2",
            email="summary2@example.com",
            name="Summary User 2",
        )
        db.add(user2)
        db.flush()

        CreatorIntelligenceSummaryRepository.upsert(
            db, creator_id=sample_user.id,
            summary_text="User A summary",
            source_profile_version="1.0",
        )
        CreatorIntelligenceSummaryRepository.upsert(
            db, creator_id=user2.id,
            summary_text="User B summary",
            source_profile_version="1.0",
        )

        a = CreatorIntelligenceSummaryRepository.get_by_creator_id(db, sample_user.id)
        b = CreatorIntelligenceSummaryRepository.get_by_creator_id(db, user2.id)
        assert a is not None
        assert b is not None
        assert a.summary_text != b.summary_text

    def test_get_by_creator_id_not_found(self, db):
        result = CreatorIntelligenceSummaryRepository.get_by_creator_id(db, 99999)
        assert result is None

    def test_delete_by_creator_id(self, db, sample_user):
        CreatorIntelligenceSummaryRepository.upsert(
            db, creator_id=sample_user.id,
            summary_text="To delete",
            source_profile_version="1.0",
        )
        CreatorIntelligenceSummaryRepository.delete_by_creator_id(db, sample_user.id)
        result = CreatorIntelligenceSummaryRepository.get_by_creator_id(db, sample_user.id)
        assert result is None






# ============================================================
# Service - Happy Path
# ============================================================


class TestGenerateSummary:

    def test_generate_with_valid_profile(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["generated"] is True
        assert result["confidence_score"] == 0.85

        saved = CreatorIntelligenceSummaryRepository.get_by_creator_id(db, sample_user.id)
        assert saved is not None
        assert "Tutorial videos outperform" in saved.summary_text
        assert saved.source_profile_version == "1.0"
        assert saved.source_profile_hash is not None

    def test_get_summary(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)
        CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)

        result = CreatorIntelligenceSummaryService.get_summary(db, sample_user.id)
        assert result is not None
        assert "Tutorial videos outperform" in result["summary_text"]
        assert result["confidence_score"] == 0.85

    def test_get_summary_not_found(self, db, sample_user):
        result = CreatorIntelligenceSummaryService.get_summary(db, sample_user.id)
        assert result is None

    def test_generates_even_with_empty_profile(self, db, sample_user):
        _create_profile(db, sample_user.id, {}, 0.0)

        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["generated"] is True
        assert result["confidence_score"] == 0.0


# ============================================================
# Service - Error Handling
# ============================================================

class TestErrorHandling:

    def test_missing_profile(self, db, sample_user):
        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["generated"] is False
        assert result["reason"] == "no_profile"

    def test_empty_profile_data_generates(self, db, sample_user):
        _create_profile(db, sample_user.id, {}, 0.0)

        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["generated"] is True


# ============================================================
# Versioning and Smart Regeneration
# ============================================================

class TestVersioning:

    def test_same_profile_skips_regeneration(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result1 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result1["generated"] is True

        result2 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result2["generated"] is False
        assert result2["reason"] == "no_changes"

    def test_confidence_change_triggers_regeneration(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result1 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result1["generated"] is True

        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.95)
        result2 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result2["generated"] is True

    def test_data_change_triggers_regeneration(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result1 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result1["generated"] is True

        modified = dict(SAMPLE_PROFILE_DATA)
        modified["strengths"] = ["New strength pattern"]
        _create_profile(db, sample_user.id, modified, 0.85)

        result2 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result2["generated"] is True


# ============================================================
# Memory Integration
# ============================================================

class TestMemoryIntegration:

    def test_memory_created_for_high_confidence(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["memory_linked"] is True

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "intelligence_summary",
        )
        assert len(memories) == 1
        assert "intelligence" in memories[0].title.lower()

    def test_memory_dedup_on_second_sync(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)

        modified = dict(SAMPLE_PROFILE_DATA)
        modified["weaknesses"] = ["New weakness"]
        _create_profile(db, sample_user.id, modified, 0.85)
        CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "intelligence_summary",
        )
        assert len(memories) == 1

    def test_memory_not_created_for_low_confidence(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.4)

        result = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result["memory_linked"] is False

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "intelligence_summary",
        )
        assert len(memories) == 0



# ============================================================
# Cost Control
# ============================================================

class TestCostControl:

    def test_no_unnecessary_regeneration(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result1 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result1["generated"] is True

        result2 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result2["generated"] is False
        assert result2["reason"] == "no_changes"

    def test_confidence_change_causes_regeneration(self, db, sample_user):
        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.85)

        result1 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result1["generated"] is True

        _create_profile(db, sample_user.id, SAMPLE_PROFILE_DATA, 0.70)
        result2 = CreatorIntelligenceSummaryService.generate_summary(db, sample_user.id)
        assert result2["generated"] is True
