import pytest
from datetime import datetime, timezone
from unittest.mock import patch

from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.repositories.creator_profile_intelligence_repository import (
    CreatorProfileIntelligenceRepository,
)
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.services.creator_profile_intelligence_service import (
    CreatorProfileIntelligenceService,
    _compute_rank_score,
    _compute_overall_confidence,
    _aggregate_winning_patterns,
    _aggregate_losing_patterns,
    _aggregate_audience,
    _aggregate_content_identity,
    _build_strengths,
    _build_weaknesses,
    _compute_changes,
    MIN_EVIDENCE,
    TOP_PATTERNS_COUNT,
)


# ============================================================
# Fixtures
# ============================================================

def _create_knowledge_node(
    db, creator_id, *,
    knowledge_type="winning_pattern",
    claim="Test pattern claim",
    conditions=None,
    evidence_count=10,
    impact_score=0.7,
    confidence_score=0.85,
):
    node = CreatorKnowledgeNode(
        creator_id=creator_id,
        knowledge_type=knowledge_type,
        claim=claim,
        conditions=conditions or {},
        evidence_count=evidence_count,
        supporting_video_ids=[1, 2, 3],
        impact_score=impact_score,
        confidence_score=confidence_score,
        validation_count=3,
    )
    db.add(node)
    db.flush()
    db.refresh(node)
    return node


# ============================================================
# Model Tests
# ============================================================

class TestCreatorProfileIntelligenceModel:

    def test_create_profile(self, db, sample_user):
        profile = CreatorProfileIntelligenceRepository.upsert(
            db,
            creator_id=sample_user.id,
            profile_data={"audience": {}, "content_identity": {}},
            confidence_score=0.75,
            knowledge_count=10,
        )
        assert profile.id is not None
        assert profile.creator_id == sample_user.id
        assert profile.confidence_score == 0.75
        assert profile.knowledge_count == 10
        assert profile.profile_data is not None

    def test_unique_creator_id(self, db, sample_user):
        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=sample_user.id,
        )
        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=sample_user.id,
            confidence_score=0.9,
        )
        profiles = db.query(CreatorProfileIntelligence).filter(
            CreatorProfileIntelligence.creator_id == sample_user.id,
        ).all()
        assert len(profiles) == 1
        assert profiles[0].confidence_score == 0.9

    def test_creator_isolation(self, db, sample_user):
        from app.models.user import User
        user2 = User(
            google_id="test_profile_2",
            email="profile2@example.com",
            name="Profile User 2",
        )
        db.add(user2)
        db.flush()

        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=sample_user.id,
            profile_data={"audience": "User A"},
        )
        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=user2.id,
            profile_data={"audience": "User B"},
        )

        a = CreatorProfileIntelligenceRepository.get_by_creator_id(db, sample_user.id)
        b = CreatorProfileIntelligenceRepository.get_by_creator_id(db, user2.id)
        assert a is not None
        assert b is not None
        assert a.profile_data["audience"] != b.profile_data["audience"]

    def test_get_by_creator_id_not_found(self, db):
        result = CreatorProfileIntelligenceRepository.get_by_creator_id(db, 99999)
        assert result is None

    def test_delete_by_creator_id(self, db, sample_user):
        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=sample_user.id,
        )
        CreatorProfileIntelligenceRepository.delete_by_creator_id(db, sample_user.id)
        result = CreatorProfileIntelligenceRepository.get_by_creator_id(db, sample_user.id)
        assert result is None


# ============================================================
# Ranking Algorithm
# ============================================================

class TestRankingAlgorithm:

    def test_rank_score_basic(self):
        score = _compute_rank_score(0.85, 0.7, 10, 30)
        assert score > 0
        assert score <= 1.0

    def test_zero_confidence_returns_zero(self):
        score = _compute_rank_score(0.0, 0.7, 10, 30)
        assert score == 0.0

    def test_low_evidence_returns_zero(self):
        score = _compute_rank_score(0.85, 0.7, 2, 30)
        assert score == 0.0

    def test_higher_evidence_higher_score(self):
        low = _compute_rank_score(0.85, 0.7, 5, 30)
        high = _compute_rank_score(0.85, 0.7, 20, 30)
        assert high > low

    def test_recency_affects_score(self):
        recent = _compute_rank_score(0.85, 0.7, 10, 10)
        old = _compute_rank_score(0.85, 0.7, 10, 200)
        assert recent > old

    def test_higher_impact_higher_score(self):
        low = _compute_rank_score(0.85, 0.3, 10, 30)
        high = _compute_rank_score(0.85, 0.9, 10, 30)
        assert high > low

    def test_negative_impact_uses_absolute(self):
        pos = _compute_rank_score(0.85, 0.7, 10, 30)
        neg = _compute_rank_score(0.85, -0.7, 10, 30)
        assert pos == neg


# ============================================================
# Overall Confidence
# ============================================================

class TestOverallConfidence:

    def test_empty_list_returns_zero(self):
        assert _compute_overall_confidence([]) == 0.0

    def test_weighted_average(self, db, sample_user):
        n1 = _create_knowledge_node(db, sample_user.id, confidence_score=0.9, evidence_count=10)
        n2 = _create_knowledge_node(db, sample_user.id, confidence_score=0.5, evidence_count=5)
        db.flush()

        ranked = [
            (n1, _compute_rank_score(n1.confidence_score, n1.impact_score, n1.evidence_count, 30)),
            (n2, _compute_rank_score(n2.confidence_score, n2.impact_score, n2.evidence_count, 30)),
        ]
        conf = _compute_overall_confidence(ranked)
        assert 0 < conf <= 1.0

    def test_capped_at_one(self, db, sample_user):
        n = _create_knowledge_node(db, sample_user.id, confidence_score=1.0, evidence_count=100)
        ranked = [
            (n, _compute_rank_score(n.confidence_score, n.impact_score, n.evidence_count, 1)),
        ]
        conf = _compute_overall_confidence(ranked)
        assert conf <= 1.0


# ============================================================
# Aggregation Functions
# ============================================================

class TestAggregation:

    def test_aggregate_content_identity_empty(self):
        result = _aggregate_content_identity([], [])
        assert result["dominant_formats"] == []
        assert result["dominant_styles"] == []

    def test_aggregate_content_identity_with_nodes(self, db, sample_user):
        n1 = _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            conditions={"content_format": "tutorial", "style": "practical"},
        )
        n2 = _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            conditions={"content_format": "tutorial"},
        )
        result = _aggregate_content_identity(
            [(n1, 0.8), (n2, 0.6)], [],
        )
        assert "tutorial" in result["dominant_formats"]
        assert "practical" in result["dominant_styles"]

    def test_aggregate_audience_empty(self):
        result = _aggregate_audience([])
        assert result["top_difficulty_levels"] == []
        assert result["audience_segments"] == {}

    def test_aggregate_audience_with_nodes(self, db, sample_user):
        n1 = _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="audience_insight",
            conditions={"difficulty_level": "beginner"},
        )
        n2 = _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="audience_insight",
            conditions={"difficulty_level": "beginner"},
        )
        result = _aggregate_audience([(n1, 0.8), (n2, 0.6)])
        assert "beginner" in result["top_difficulty_levels"]

    def test_aggregate_winning_patterns_empty(self):
        assert _aggregate_winning_patterns([]) == []

    def test_aggregate_winning_patterns_limits(self, db, sample_user):
        nodes = []
        for i in range(10):
            n = _create_knowledge_node(
                db, sample_user.id,
                knowledge_type="winning_pattern",
                claim=f"Winning pattern {i}",
                confidence_score=0.8,
                impact_score=0.6,
                evidence_count=10,
            )
            nodes.append((n, 0.5))
        result = _aggregate_winning_patterns(nodes)
        assert len(result) <= TOP_PATTERNS_COUNT

    def test_build_strengths(self, db, sample_user):
        patterns = [
            {"claim": "Tutorial videos perform best"},
            {"claim": "Beginner content drives growth"},
        ]
        strengths = _build_strengths(patterns)
        assert len(strengths) == 2
        assert "Tutorial videos perform best" in strengths

    def test_build_weaknesses(self, db, sample_user):
        patterns = [
            {"claim": "Advanced content underperforms"},
        ]
        weaknesses = _build_weaknesses(patterns)
        assert len(weaknesses) == 1


# ============================================================
# Change Detection
# ============================================================

class TestChangeDetection:

    def test_no_old_profile(self):
        changes = _compute_changes(None, {"audience": {}})
        assert changes["new_profile"] is True

    def test_audience_change(self):
        old = {"audience": {"top_difficulty_levels": ["beginner"]}}
        new = {"audience": {"top_difficulty_levels": ["advanced"]}}
        changes = _compute_changes(old, new)
        assert "audience" in changes
        assert changes["audience"]["from"] == ["beginner"]

    def test_no_change(self):
        old = {"audience": {"top_difficulty_levels": ["beginner"]}, "strengths": [], "weaknesses": []}
        new = {"audience": {"top_difficulty_levels": ["beginner"]}, "strengths": [], "weaknesses": []}
        changes = _compute_changes(old, new)
        assert changes == {}

    def test_strength_gained(self):
        old = {"strengths": ["Old strength"], "weaknesses": []}
        new = {"strengths": ["Old strength", "New strength"], "weaknesses": []}
        changes = _compute_changes(old, new)
        assert "strengths" in changes
        assert "New strength" in changes["strengths"]["gained"]

    def test_weakness_lost(self):
        old = {"strengths": [], "weaknesses": ["Old weakness", "Fixed weakness"]}
        new = {"strengths": [], "weaknesses": ["Old weakness"]}
        changes = _compute_changes(old, new)
        assert "weaknesses" in changes
        assert "Fixed weakness" in changes["weaknesses"]["lost"]


# ============================================================
# Profile Generation
# ============================================================

class TestProfileGeneration:

    def test_no_knowledge_nodes(self, db, sample_user):
        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is False
        assert result["reason"] == "no_knowledge"

    def test_single_winning_pattern(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform",
            conditions={"content_format": "tutorial"},
            evidence_count=10,
            impact_score=0.7,
            confidence_score=0.85,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is True
        assert result["confidence_score"] > 0
        assert result["knowledge_count"] > 0

        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(db, sample_user.id)
        assert profile is not None
        assert profile.profile_data["winning_patterns"][0]["claim"] == "Tutorial videos outperform"
        assert "tutorial" in profile.profile_data["content_identity"]["dominant_formats"]

    def test_multiple_patterns_aggregated(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform",
            conditions={"content_format": "tutorial", "style": "practical"},
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.9,
        )
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="losing_pattern",
            claim="Opinion videos underperform",
            conditions={"content_format": "vlog"},
            evidence_count=8,
            impact_score=-0.6,
            confidence_score=0.75,
        )
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="audience_insight",
            claim="Beginner content resonates",
            conditions={"difficulty_level": "beginner"},
            evidence_count=12,
            impact_score=0.7,
            confidence_score=0.85,
        )
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="content_strategy",
            claim="Practical style works well",
            conditions={"style": "practical"},
            evidence_count=7,
            impact_score=0.5,
            confidence_score=0.7,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is True
        assert result["confidence_score"] > 0

        profile = result["profile_data"]
        assert len(profile["winning_patterns"]) >= 1
        assert len(profile["losing_patterns"]) >= 1
        assert len(profile["strengths"]) >= 1
        assert len(profile["weaknesses"]) >= 1
        assert profile["knowledge_summary"]["total_nodes"] == 4

    def test_weak_knowledge_is_filtered(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Weak pattern",
            evidence_count=2,
            impact_score=0.1,
            confidence_score=0.2,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is False

    def test_competing_patterns_ranked(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Strong winning pattern",
            conditions={"content_format": "tutorial"},
            evidence_count=20,
            impact_score=0.9,
            confidence_score=0.95,
        )
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Weak winning pattern",
            conditions={"content_format": "shorts"},
            evidence_count=3,
            impact_score=0.2,
            confidence_score=0.3,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is True
        profile = result["profile_data"]
        winning = profile["winning_patterns"]
        assert len(winning) >= 1
        assert winning[0]["claim"] == "Strong winning pattern"

    def test_get_profile_not_found(self, db, sample_user):
        result = CreatorProfileIntelligenceService.get_profile(db, sample_user.id)
        assert result is None

    def test_get_profile_found(self, db, sample_user):
        CreatorProfileIntelligenceRepository.upsert(
            db, creator_id=sample_user.id,
            profile_data={"audience": {}, "content_identity": {}},
            confidence_score=0.8,
            knowledge_count=5,
        )
        result = CreatorProfileIntelligenceService.get_profile(db, sample_user.id)
        assert result is not None
        assert result["confidence_score"] == 0.8
        assert result["knowledge_count"] == 5


# ============================================================
# Profile Evolution
# ============================================================

class TestProfileEvolution:

    def test_re_generation_updates_profile(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Initial pattern",
            conditions={"content_format": "tutorial"},
            evidence_count=10,
            impact_score=0.7,
            confidence_score=0.85,
        )
        db.flush()

        result1 = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result1["updated"] is True

        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="New stronger pattern",
            conditions={"content_format": "educational"},
            evidence_count=25,
            impact_score=0.95,
            confidence_score=0.98,
        )
        db.flush()

        result2 = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result2["updated"] is True

        profile = result2["profile_data"]
        winning = profile["winning_patterns"]
        assert any("New stronger pattern" in w["claim"] for w in winning)

    def test_changes_tracked_on_update(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials are best",
            conditions={"content_format": "tutorial"},
            evidence_count=10,
            impact_score=0.7,
            confidence_score=0.85,
        )
        db.flush()

        result1 = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result1["changes"]["new_profile"] is True

        result2 = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        if result2["updated"]:
            assert "changes" in result2


# ============================================================
# Memory Integration
# ============================================================

class TestMemoryIntegration:

    def test_memory_created_for_high_confidence(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials perform well",
            conditions={"content_format": "tutorial"},
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.9,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["memory_linked"] is True

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "profile_intelligence",
        )
        assert len(memories) == 1

    def test_memory_dedup_on_second_sync(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials perform well",
            conditions={"content_format": "tutorial"},
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.9,
        )
        db.flush()

        CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)

        CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "profile_intelligence",
        )
        assert len(memories) == 1

    def test_memory_not_created_for_low_confidence(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="winning_pattern",
            claim="Weak pattern",
            evidence_count=5,
            impact_score=0.3,
            confidence_score=0.4,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result.get("updated") is False or result.get("memory_linked") is False



# ============================================================
# Edge Cases
# ============================================================

class TestEdgeCases:

    def test_only_losing_patterns(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="losing_pattern",
            claim="Vlogs underperform",
            conditions={"content_format": "vlog"},
            evidence_count=10,
            impact_score=-0.7,
            confidence_score=0.85,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is True
        profile = result["profile_data"]
        assert len(profile["losing_patterns"]) >= 1
        assert len(profile["winning_patterns"]) == 0
        assert len(profile["weaknesses"]) >= 1

    def test_structure_insight_handled(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id,
            knowledge_type="structure_insight",
            claim="Problem-solution structure works",
            conditions={"structure_pattern": "problem, solution, conclusion"},
            evidence_count=8,
            impact_score=0.6,
            confidence_score=0.75,
        )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is True
        assert result["confidence_score"] > 0

    def test_all_nodes_minimal_evidence(self, db, sample_user):
        for i in range(3):
            _create_knowledge_node(
                db, sample_user.id,
                knowledge_type="winning_pattern",
                claim=f"Pattern {i}",
                evidence_count=3,
                impact_score=0.5,
                confidence_score=0.6,
            )
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["updated"] is False
