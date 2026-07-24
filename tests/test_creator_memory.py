from datetime import datetime, timezone

import pytest

from app.models.creator_memory import CreatorMemory
from app.models.creator_profile import CreatorProfile
from app.models.recommendation import Recommendation
from app.repositories.creator_memory_repository import CreatorMemoryRepository
from app.repositories.creator_profile_repository import CreatorProfileRepository
from app.services.creator_memory_service import CreatorMemoryService
from app.services.recommendation_feedback_service import (
    RecommendationFeedbackService,
)


# ============================================================
# Database — Memory Creation
# ============================================================

class TestCreatorMemoryModel:

    def test_create_memory(self, db, sample_user):
        memory = CreatorMemory(
            user_id=sample_user.id,
            memory_type="content_pattern",
            title="Test memory",
            content="Educational videos perform best",
            importance_score=0.8,
            source="test",
        )
        db.add(memory)
        db.flush()
        db.refresh(memory)

        assert memory.id is not None
        assert memory.memory_type == "content_pattern"
        assert memory.title == "Test memory"
        assert memory.importance_score == 0.8
        assert memory.source == "test"
        assert memory.created_at is not None
        assert memory.updated_at is not None

    def test_user_isolation(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="User A memory",
            content="User A content",
        )
        other_memories = CreatorMemoryRepository.get_by_user_id(db, 99999)
        assert len(other_memories) == 0

        user_memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(user_memories) == 1

    def test_update_memory(self, db, sample_user):
        memory = CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="ai_observation",
            title="Original title",
            content="Original content",
            importance_score=0.5,
        )

        updated = CreatorMemoryRepository.update(
            db, memory,
            title="Updated title",
            importance_score=0.9,
        )

        assert updated.title == "Updated title"
        assert updated.importance_score == 0.9
        assert updated.content == "Original content"

    def test_delete_memory(self, db, sample_user):
        memory = CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="To delete",
            content="Content to delete",
        )
        mem_id = memory.id

        CreatorMemoryRepository.delete(db, memory)
        deleted = CreatorMemoryRepository.get_by_id(db, mem_id)
        assert deleted is None

    def test_memory_types_validation(self):
        assert "content_pattern" in CreatorMemory.MEMORY_TYPES
        assert "audience_behavior" in CreatorMemory.MEMORY_TYPES
        assert "successful_strategy" in CreatorMemory.MEMORY_TYPES
        assert "failed_strategy" in CreatorMemory.MEMORY_TYPES
        assert "creator_goal" in CreatorMemory.MEMORY_TYPES
        assert "ai_observation" in CreatorMemory.MEMORY_TYPES
        assert "recommendation_history" in CreatorMemory.MEMORY_TYPES


# ============================================================
# Database — Creator Profile
# ============================================================

class TestCreatorProfileModel:

    def test_create_profile(self, db, sample_user):
        profile = CreatorProfile(
            user_id=sample_user.id,
            summary="Test summary",
            strengths="Strength A, Strength B",
            weaknesses="Weakness A",
            opportunities="Opportunity A",
            risks="Risk A",
        )
        db.add(profile)
        db.flush()
        db.refresh(profile)

        assert profile.id is not None
        assert profile.summary == "Test summary"
        assert profile.generated_at is not None

    def test_profile_unique_per_user(self, db, sample_user):
        CreatorProfileRepository.upsert(
            db, user_id=sample_user.id,
            summary="First profile",
        )
        CreatorProfileRepository.upsert(
            db, user_id=sample_user.id,
            summary="Updated profile",
        )

        profiles = db.query(CreatorProfile).filter(
            CreatorProfile.user_id == sample_user.id,
        ).all()
        assert len(profiles) == 1
        assert profiles[0].summary == "Updated profile"

    def test_profile_user_isolation(self, db, sample_user):
        CreatorProfileRepository.upsert(
            db, user_id=sample_user.id,
            summary="User A profile",
        )
        other = CreatorProfileRepository.get_by_user_id(db, 99999)
        assert other is None


# ============================================================
# Repository — Query Methods
# ============================================================

class TestCreatorMemoryRepository:

    def test_get_by_user_and_type(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Pattern 1",
            content="Content pattern A",
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="successful_strategy",
            title="Strategy 1",
            content="Strategy A worked",
        )

        content_memories = CreatorMemoryRepository.get_by_user_and_type(
            db, sample_user.id, "content_pattern",
        )
        assert len(content_memories) == 1
        assert content_memories[0].memory_type == "content_pattern"

    def test_get_important_memories(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Low importance",
            content="Less important",
            importance_score=0.3,
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="High importance",
            content="Very important",
            importance_score=0.9,
        )

        important = CreatorMemoryRepository.get_important(
            db, sample_user.id, min_importance=0.6,
        )
        assert len(important) == 1
        assert important[0].title == "High importance"

    def test_get_by_source(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="From analysis",
            content="Analysis result",
            source="analysis_pipeline",
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="From feedback",
            content="Feedback result",
            source="feedback_loop",
        )

        from_analysis = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "analysis_pipeline",
        )
        assert len(from_analysis) == 1
        assert from_analysis[0].source == "analysis_pipeline"

    def test_count_by_user_and_type(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Pattern A",
            content="Content pattern A",
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Pattern B",
            content="Content pattern B",
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="successful_strategy",
            title="Strategy A",
            content="Strategy A",
        )

        count = CreatorMemoryRepository.count_by_user_and_type(
            db, sample_user.id, "content_pattern",
        )
        assert count == 2

    def test_find_similar(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Educational content",
            content="Educational videos with practical examples perform best for tutorials",
        )

        similar = CreatorMemoryRepository.find_similar(
            db, sample_user.id,
            "Educational videos with practical examples perform best",
            threshold=0.7,
        )
        assert similar is not None
        assert similar.title == "Educational content"

    def test_find_similar_no_match(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Educational content",
            content="Educational videos with practical examples perform best",
        )

        not_similar = CreatorMemoryRepository.find_similar(
            db, sample_user.id,
            "Completely unrelated topic about cooking recipes",
            threshold=0.5,
        )
        assert not_similar is None

    def test_delete_by_user_id(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="To delete",
            content="Will be deleted",
        )
        CreatorMemoryRepository.delete_by_user_id(db, sample_user.id)
        remaining = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(remaining) == 0


# ============================================================
# Service — Memory Extraction
# ============================================================

class TestCreatorMemoryService:

    def test_create_memory_via_service(self, db, sample_user):
        result = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="content_pattern",
            title="Test via service",
            content="Service creates memories correctly",
            importance_score=0.75,
            source="test",
        )

        assert result["memory_type"] == "content_pattern"
        assert result["title"] == "Test via service"
        assert result["importance_score"] == 0.75
        assert result["source"] == "test"
        assert result["id"] is not None

    def test_duplicate_prevention(self, db, sample_user):
        content = "Educational videos with practical examples outperform entertainment by 38%"

        first = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="successful_strategy",
            title="First try",
            content=content,
        )
        second = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="successful_strategy",
            title="Duplicated",
            content=content,
        )

        assert first["id"] == second["id"]

        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 1

    def test_invalid_memory_type_raises(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid memory_type"):
            CreatorMemoryService.create_memory(
                db,
                user_id=sample_user.id,
                memory_type="invalid_type",
                title="Bad type",
                content="This should fail",
            )

    def test_extract_memories_from_growth_accelerating(self, db, sample_user):
        growth_result = {
            "growth_status": "accelerating",
            "confidence": 0.85,
        }

        created = CreatorMemoryService.extract_memories_from_growth(
            db, sample_user.id, growth_result=growth_result,
        )

        assert len(created) >= 1
        memory_types = [m["memory_type"] for m in created]
        assert "successful_strategy" in memory_types

    def test_extract_memories_from_growth_declining(self, db, sample_user):
        growth_result = {
            "growth_status": "declining",
            "confidence": 0.75,
        }

        created = CreatorMemoryService.extract_memories_from_growth(
            db, sample_user.id, growth_result=growth_result,
        )

        assert len(created) >= 1
        memory_types = [m["memory_type"] for m in created]
        assert "failed_strategy" in memory_types

    def test_extract_memories_from_growth_no_result(self, db, sample_user):
        created = CreatorMemoryService.extract_memories_from_growth(
            db, sample_user.id, growth_result=None,
        )
        assert len(created) == 0

    def test_extract_memories_from_feedback_applied(self, db, sample_user):
        result = CreatorMemoryService.extract_memories_from_feedback(
            db,
            user_id=sample_user.id,
            recommendation_type="content",
            feedback_type="applied",
            recommendation_content="Create more tutorial videos about Python",
        )

        assert result is not None
        assert result["memory_type"] == "successful_strategy"
        assert result["source"] == "feedback_loop"

    def test_extract_memories_from_feedback_not_useful(self, db, sample_user):
        result = CreatorMemoryService.extract_memories_from_feedback(
            db,
            user_id=sample_user.id,
            recommendation_type="upload",
            feedback_type="not_useful",
            recommendation_content="Upload daily shorts",
        )

        assert result is not None
        assert result["memory_type"] == "failed_strategy"
        assert result["source"] == "feedback_loop"
        assert "Avoid" in result["content"]

    def test_extract_memories_from_feedback_remind_later(self, db, sample_user):
        result = CreatorMemoryService.extract_memories_from_feedback(
            db,
            user_id=sample_user.id,
            recommendation_type="content",
            feedback_type="remind_later",
        )

        assert result is None


# ============================================================
# Recommendation Feedback → Memory Creation (Feature 4)
# ============================================================

class TestFeedbackLearningLoop:

    def test_applied_feedback_creates_successful_strategy_memory(self, db, sample_user):
        rec = Recommendation(
            user_id=sample_user.id,
            recommendation_type="content",
            content="Create more tutorial videos",
            content_hash=Recommendation.compute_hash("content", "Create more tutorial videos"),
            confidence=0.85,
        )
        db.add(rec)
        db.flush()

        RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=rec.id,
            user_id=sample_user.id,
            feedback_type="applied",
        )

        memories = CreatorMemoryRepository.get_by_user_and_type(
            db, sample_user.id, "successful_strategy",
        )
        assert len(memories) >= 1

    def test_not_useful_feedback_creates_failed_strategy_memory(self, db, sample_user):
        rec = Recommendation(
            user_id=sample_user.id,
            recommendation_type="upload",
            content="Upload daily shorts",
            content_hash=Recommendation.compute_hash("upload", "Upload daily shorts"),
            confidence=0.7,
        )
        db.add(rec)
        db.flush()

        RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=rec.id,
            user_id=sample_user.id,
            feedback_type="not_useful",
        )

        memories = CreatorMemoryRepository.get_by_user_and_type(
            db, sample_user.id, "failed_strategy",
        )
        assert len(memories) >= 1


# ============================================================
# Creator Profile Intelligence (Feature 5)
# ============================================================

class TestCreatorProfileIntelligence:

    def test_extract_and_generate_profile(self, db, sample_user):
        profile = CreatorMemoryService.extract_and_generate_profile(
            db, sample_user.id,
        )

        assert profile is not None
        assert "summary" in profile
        assert "strengths" in profile
        assert "weaknesses" in profile
        assert "opportunities" in profile
        assert "risks" in profile

    def test_profile_stored_and_retrievable(self, db, sample_user):
        CreatorMemoryService.extract_and_generate_profile(
            db, sample_user.id,
        )

        stored = CreatorProfileRepository.get_by_user_id(db, sample_user.id)
        assert stored is not None
        assert stored.user_id == sample_user.id
        assert stored.generated_at is not None

    def test_profile_upsert_updates_existing(self, db, sample_user):
        first = CreatorProfileRepository.upsert(
            db, user_id=sample_user.id,
            summary="Original summary",
            strengths="Strength A",
        )
        second = CreatorProfileRepository.upsert(
            db, user_id=sample_user.id,
            summary="Updated summary",
            strengths="Strength B",
        )

        assert first.id == second.id
        stored = CreatorProfileRepository.get_by_user_id(db, sample_user.id)
        assert stored.summary == "Updated summary"
        assert stored.strengths == "Strength B"

    def test_memory_type_enum_completeness(self):
        expected_types = {
            "content_pattern",
            "audience_behavior",
            "successful_strategy",
            "failed_strategy",
            "creator_goal",
            "ai_observation",
            "recommendation_history",
        }
        assert CreatorMemory.MEMORY_TYPES == expected_types

# ============================================================
# Creator Memories API - Schema Validation
# ============================================================

class TestCreatorMemoryAPI:

    def test_get_memories_empty(self, db, sample_user):
        memories = CreatorMemoryService.get_memories(db, sample_user.id)
        assert memories == []

    def test_get_important_memories_empty(self, db, sample_user):
        important = CreatorMemoryService.get_important_memories(
            db, sample_user.id, min_importance=0.6,
        )
        assert important == []

    def test_get_memories_by_type(self, db, sample_user):
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Pattern memory",
            content="Pattern content",
        )
        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type="successful_strategy",
            title="Strategy memory",
            content="Strategy content",
        )

        content_memories = CreatorMemoryService.get_memories(
            db, sample_user.id, memory_type="content_pattern",
        )
        assert len(content_memories) == 1
        assert content_memories[0]["memory_type"] == "content_pattern"

    def test_create_memory_api_shape(self, db, sample_user):
        result = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="ai_observation",
            title="API shape test",
            content="Testing response shape",
        )

        expected_keys = {
            "id", "user_id", "memory_type", "title", "content",
            "importance_score", "source", "memory_hash",
            "created_at", "updated_at",
        }
        assert set(result.keys()) == expected_keys
