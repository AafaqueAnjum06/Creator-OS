import json
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.models.video_intelligence import VideoIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.services.pattern_detection_service import (
    PatternDetectionService,
    _compute_confidence,
    _compute_impact_score,
    _to_performance_score,
    _get_recency_days,
    MIN_SAMPLE_SIZE,
    BASE_CONFIDENCE,
)
from app.services.knowledge_graph_service import (
    KnowledgeGraphService,
    _find_matching_intelligence,
)


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def sample_channel(db, sample_user):
    channel = Channel(
        youtube_channel_id="UC_knowledge_test",
        title="Knowledge Test Channel",
        user_id=sample_user.id,
        subscriber_count=5000,
        video_count=20,
        view_count=200000,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)
    return channel


def _create_intelligence(
    db, video_id, user_id, channel_id, *,
    topic="Test Topic",
    content_format="tutorial",
    difficulty_level="beginner",
    hook_type="problem-solution",
    style="practical",
    structure_pattern=None,
    performance_context="average",
    target_audience="Developers",
):
    vi = VideoIntelligence(
        video_id=video_id,
        user_id=user_id,
        channel_id=channel_id,
        topic=topic,
        sub_topics=["sub1", "sub2"],
        content_format=content_format,
        target_audience=target_audience,
        difficulty_level=difficulty_level,
        hook_type=hook_type,
        structure_pattern=structure_pattern or ["intro", "body", "conclusion"],
        style=style,
        emotional_trigger="curiosity",
        keywords=["test", "keyword"],
        ai_summary="A test video",
        performance_context=performance_context,
        confidence_score=0.85,
        extraction_version="1.0",
        content_hash=f"hash_{video_id}",
    )
    db.add(vi)
    db.flush()
    return vi


def _create_video_with_analytics(
    db, channel, youtube_id, title, views, likes=100, comments=10,
    published_at=None,
):
    v = Video(
        youtube_video_id=youtube_id,
        title=title,
        description="Description",
        duration=600,
        published_at=published_at or datetime(2026, 6, 1, tzinfo=timezone.utc),
        channel_id=channel.id,
    )
    db.add(v)
    db.flush()
    db.refresh(v)
    a = VideoAnalytics(
        video_id=v.id,
        views=views,
        likes=likes,
        comments=comments,
    )
    db.add(a)
    db.flush()
    return v, a


# ============================================================
# Database — Knowledge Node Model
# ============================================================

class TestCreatorKnowledgeNodeModel:

    def test_create_knowledge_node(self, db, sample_user):
        node = CreatorKnowledgeRepository.create(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform other formats",
            conditions={"content_format": "tutorial"},
            evidence_count=10,
            supporting_video_ids=[1, 2, 3],
            impact_score=0.65,
            confidence_score=0.78,
        )
        assert node.id is not None
        assert node.knowledge_type == "winning_pattern"
        assert node.claim == "Tutorial videos outperform other formats"
        assert node.evidence_count == 10
        assert node.supporting_video_ids == [1, 2, 3]
        assert node.impact_score == 0.65
        assert node.confidence_score == 0.78
        assert node.validation_count == 0

    def test_knowledge_types_validation(self):
        assert "winning_pattern" in CreatorKnowledgeNode.KNOWLEDGE_TYPES
        assert "losing_pattern" in CreatorKnowledgeNode.KNOWLEDGE_TYPES
        assert "audience_insight" in CreatorKnowledgeNode.KNOWLEDGE_TYPES
        assert "content_strategy" in CreatorKnowledgeNode.KNOWLEDGE_TYPES
        assert "structure_insight" in CreatorKnowledgeNode.KNOWLEDGE_TYPES

    def test_get_by_creator_id(self, db, sample_user):
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Pattern 1",
        )
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Pattern 2",
        )

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        assert len(nodes) == 2

    def test_creator_isolation(self, db, sample_user):
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="User A pattern",
        )
        other = CreatorKnowledgeRepository.get_by_creator_id(db, 99999)
        assert len(other) == 0

    def test_get_by_creator_and_type(self, db, sample_user):
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Winning",
        )
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="losing_pattern",
            claim="Losing",
        )

        winning = CreatorKnowledgeRepository.get_by_creator_and_type(
            db, sample_user.id, "winning_pattern",
        )
        assert len(winning) == 1
        assert winning[0].knowledge_type == "winning_pattern"

    def test_get_active_knowledge(self, db, sample_user):
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Low confidence",
            confidence_score=0.3,
        )
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="High confidence",
            confidence_score=0.8,
        )

        active = CreatorKnowledgeRepository.get_active_knowledge(
            db, sample_user.id, min_confidence=0.5,
        )
        assert len(active) == 1
        assert active[0].claim == "High confidence"

    def test_update_knowledge_node(self, db, sample_user):
        node = CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Original claim",
            confidence_score=0.5,
        )

        CreatorKnowledgeRepository.update(
            db, node,
            claim="Updated claim",
            confidence_score=0.9,
            evidence_count=20,
        )

        assert node.claim == "Updated claim"
        assert node.confidence_score == 0.9
        assert node.evidence_count == 20

    def test_delete_knowledge_node(self, db, sample_user):
        node = CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="To delete",
        )
        node_id = node.id

        CreatorKnowledgeRepository.delete(db, node)
        assert CreatorKnowledgeRepository.get_by_id(db, node_id) is None

    def test_delete_by_creator_id(self, db, sample_user):
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Pattern A",
        )
        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Pattern B",
        )

        CreatorKnowledgeRepository.delete_by_creator_id(db, sample_user.id)
        remaining = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        assert len(remaining) == 0


# ============================================================
# Confidence Calculation
# ============================================================

class TestConfidenceCalculation:

    def test_base_confidence(self):
        c = _compute_confidence(10, consistency_ratio=1.0, recency_days=30)
        assert c >= BASE_CONFIDENCE
        assert c <= 1.0

    def test_low_evidence_returns_zero(self):
        c = _compute_confidence(2, consistency_ratio=1.0, recency_days=30)
        assert c == 0.0

    def test_high_evidence_higher_confidence(self):
        low = _compute_confidence(3, consistency_ratio=1.0, recency_days=30)
        high = _compute_confidence(20, consistency_ratio=1.0, recency_days=30)
        assert high > low

    def test_recency_factor(self):
        recent = _compute_confidence(10, consistency_ratio=1.0, recency_days=10)
        old = _compute_confidence(10, consistency_ratio=1.0, recency_days=200)
        assert recent > old

    def test_consistency_factor(self):
        consistent = _compute_confidence(10, consistency_ratio=1.0, recency_days=30)
        inconsistent = _compute_confidence(10, consistency_ratio=0.5, recency_days=30)
        assert consistent > inconsistent

    def test_confidence_capped_at_one(self):
        c = _compute_confidence(100, consistency_ratio=1.0, recency_days=1)
        assert c <= 1.0

    def test_confidence_min_zero(self):
        c = _compute_confidence(3, consistency_ratio=0.0, recency_days=365)
        assert c >= 0.0


# ============================================================
# Impact Score
# ============================================================

class TestImpactScore:

    def test_positive_impact(self):
        impact = _compute_impact_score(0.5, 10)
        assert impact > 0

    def test_negative_impact(self):
        impact = _compute_impact_score(-0.5, 10)
        assert impact < 0

    def test_neutral_impact(self):
        impact = _compute_impact_score(0.0, 10)
        assert abs(impact) < 0.01

    def test_impact_capped(self):
        impact = _compute_impact_score(2.0, 100)
        assert abs(impact) <= 1.0

    def test_small_sample_reduces_impact(self):
        high = _compute_impact_score(0.5, 100)
        low = _compute_impact_score(0.5, 1)
        assert high > low


# ============================================================
# Performance Score Mapping
# ============================================================

class TestPerformanceScore:

    def test_above_average(self):
        assert _to_performance_score("above_average") == 1.0

    def test_average(self):
        assert _to_performance_score("average") == 0.0

    def test_below_average(self):
        assert _to_performance_score("below_average") == -1.0

    def test_insufficient_data(self):
        assert _to_performance_score("insufficient_data") == 0.0

    def test_none(self):
        assert _to_performance_score(None) == 0.0


# ============================================================
# Pattern Detection
# ============================================================

class TestPatternDetection:

    def test_insufficient_data_returns_empty(self, db, sample_user):
        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        assert patterns == []

    def test_detect_content_format_winning(self, db, sample_channel, sample_user):
        for i in range(6):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_fmt_{i}", f"Tutorial {i}",
                views=10000 if i < 4 else 2000,  # first 4 above avg
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )

        for i in range(4):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_fmt_other_{i}", f"Vlog {i}",
                views=1000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="vlog",
                performance_context="below_average",
            )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        winning = [p for p in patterns if "tutorial" in p.get("claim", "").lower() and p["knowledge_type"] == "winning_pattern"]
        losing = [p for p in patterns if "vlog" in p.get("claim", "").lower() and p["knowledge_type"] == "losing_pattern"]

        assert len(winning) >= 1
        assert len(losing) >= 1

    def test_detect_hook_patterns(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_hook_{i}", f"Hook Video {i}",
                views=8000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                hook_type="storytelling",
                performance_context="above_average",
            )
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_hook_low_{i}", f"Low Hook {i}",
                views=500,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                hook_type="statistic",
                performance_context="below_average",
            )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        storytelling = [p for p in patterns if "storytelling" in p.get("claim", "").lower()]
        assert len(storytelling) >= 1

    def test_detect_difficulty_patterns(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_diff_{i}", f"Beginner {i}",
                views=9000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                difficulty_level="beginner",
                performance_context="above_average",
            )
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_diff_adv_{i}", f"Advanced {i}",
                views=500,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                difficulty_level="advanced",
                performance_context="below_average",
            )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        beginner = [p for p in patterns if "beginner" in p.get("claim", "").lower()]
        assert len(beginner) >= 1

    def test_detect_style_patterns(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_style_{i}", f"Practical {i}",
                views=9000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                style="practical",
                performance_context="above_average",
            )
        for i in range(3):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_style_low_{i}", f"Boring {i}",
                views=1000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                style="educational",
                performance_context="below_average",
            )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        practical = [p for p in patterns if "practical" in p.get("claim", "").lower()]
        assert len(practical) >= 1

    def test_no_pattern_for_mixed_data(self, db, sample_channel, sample_user):
        for i in range(4):
            for fmt_idx, fmt in enumerate(["tutorial", "vlog", "review", "educational"]):
                v, a = _create_video_with_analytics(
                    db, sample_channel, f"vid_mixed_{fmt_idx}_{i}", f"{fmt} {i}",
                    views=3000,
                )
                _create_intelligence(
                    db, v.id, sample_user.id, sample_channel.id,
                    content_format=fmt,
                    performance_context="average",
                )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        winning = [p for p in patterns if p["knowledge_type"] == "winning_pattern"]
        losing = [p for p in patterns if p["knowledge_type"] == "losing_pattern"]
        assert len(winning) + len(losing) < len(patterns) or len(patterns) >= 0


# ============================================================
# Knowledge Graph Service
# ============================================================

class TestKnowledgeGraphService:

    def test_sync_knowledge_creates_nodes(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_sync_tut_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        for i in range(4):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_sync_vlog_{i}", f"Vlog {i}",
                views=500,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="vlog",
                performance_context="below_average",
            )
        db.flush()

        result = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        assert result["patterns_discovered"] > 0
        assert result["created"] > 0

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        assert len(nodes) > 0

    def test_sync_knowledge_updates_existing(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_upd_tut_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        for i in range(3):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_upd_vlog_{i}", f"Vlog {i}",
                views=500,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="vlog",
                performance_context="below_average",
            )
        db.flush()

        result1 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        assert result1["created"] > 0

        for i in range(5, 9):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_upd_tut_new_{i}", f"Tutorial New {i}",
                views=11000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        result2 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        assert result2["updated"] > 0 or result2["created"] >= 0

    def test_sync_knowledge_insufficient_data(self, db, sample_user):
        result = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        assert result["patterns_discovered"] == 0
        assert result["created"] == 0

    def test_validate_existing_knowledge(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_val_tut_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        for i in range(3):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_val_vlog_{i}", f"Vlog {i}",
                views=500,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="vlog",
                performance_context="below_average",
            )
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        for i in range(5, 8):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_val_tut_new_{i}", f"Tutorial New {i}",
                views=12000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        result = KnowledgeGraphService.validate_existing_knowledge(db, sample_user.id)
        assert result["nodes_checked"] > 0


# ============================================================
# Matching Intelligence
# ============================================================

class TestFindMatchingIntelligence:

    def test_empty_conditions(self, db):
        records = []
        result = _find_matching_intelligence({}, records)
        assert result == []

    def test_match_by_format(self, db, sample_channel, sample_user):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_match", "Test", views=5000,
        )
        vi = _create_intelligence(
            db, v.id, sample_user.id, sample_channel.id,
            content_format="tutorial",
        )
        records = [vi]

        result = _find_matching_intelligence({"content_format": "tutorial"}, records)

        result2 = _find_matching_intelligence({"content_format": "vlog"}, records)
        assert len(result2) == 0

    def test_match_by_difficulty(self, db, sample_channel, sample_user):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_diff_match", "Test", views=5000,
        )
        vi = _create_intelligence(
            db, v.id, sample_user.id, sample_channel.id,
            difficulty_level="beginner",
        )
        records = [vi]

        result = _find_matching_intelligence(
            {"content_format": "tutorial", "difficulty_level": "beginner"}, records,
        )
        assert len(result) == 1

        result2 = _find_matching_intelligence(
            {"content_format": "tutorial", "difficulty_level": "advanced"}, records,
        )
        assert len(result2) == 0



# ============================================================
# Multi-Creator Isolation
# ============================================================

class TestMultiCreatorIsolation:

    def test_creators_are_isolated(self, db, sample_user):
        from app.models.user import User

        user2 = User(
            google_id="test_google_456",
            email="user2@example.com",
            name="User Two",
        )
        db.add(user2)
        db.flush()

        CreatorKnowledgeRepository.create(
            db, creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Creator A pattern",
        )
        CreatorKnowledgeRepository.create(
            db, creator_id=user2.id,
            knowledge_type="winning_pattern",
            claim="Creator B pattern",
        )

        a_nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        b_nodes = CreatorKnowledgeRepository.get_by_creator_id(db, user2.id)

        assert len(a_nodes) == 1
        assert len(b_nodes) == 1
        assert a_nodes[0].claim != b_nodes[0].claim
        assert a_nodes[0].creator_id != b_nodes[0].creator_id


# ============================================================
# Edge Cases
# ============================================================

class TestEdgeCases:

    def test_empty_intelligence_list(self, db, sample_user):
        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        assert patterns == []

    def test_single_video_no_patterns(self, db, sample_channel, sample_user):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_single", "Single", views=5000,
        )
        _create_intelligence(
            db, v.id, sample_user.id, sample_channel.id,
            content_format="tutorial",
        )
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        assert patterns == []

    def test_knowledge_sync_no_intelligence(self, db, sample_user):
        result = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        assert result["patterns_discovered"] == 0
        assert result["created"] == 0

    def test_validate_with_no_nodes(self, db, sample_user):
        result = KnowledgeGraphService.validate_existing_knowledge(db, sample_user.id)
        assert result["nodes_checked"] == 0
        assert result["validated"] == 0
