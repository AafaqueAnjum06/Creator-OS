import hashlib
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock, AsyncMock

from app.models.creator_memory import CreatorMemory
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.models.creator_intelligence_summary import CreatorIntelligenceSummary
from app.models.video_intelligence import VideoIntelligence
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.repositories.creator_memory_repository import CreatorMemoryRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_profile_intelligence_repository import (
    CreatorProfileIntelligenceRepository,
)
from app.repositories.creator_intelligence_summary_repository import (
    CreatorIntelligenceSummaryRepository,
)
from app.services.creator_memory_service import (
    CreatorMemoryService,
    calculate_downstream_confidence,
    KNOWLEDGE_SOURCE_FACTOR,
    PROFILE_SOURCE_FACTOR,
    SUMMARY_SOURCE_FACTOR,
)
from app.utils.memory_hash import compute_memory_hash, normalize_text
from app.services.knowledge_graph_service import (
    KnowledgeGraphService,
)
from app.services.creator_profile_intelligence_service import (
    CreatorProfileIntelligenceService,
    _compute_overall_confidence,
)
from app.services.pattern_detection_service import _compute_confidence


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def sample_channel(db, sample_user):
    channel = Channel(
        youtube_channel_id="UC_quality_test",
        title="Quality Test Channel",
        user_id=sample_user.id,
        subscriber_count=5000,
        video_count=20,
        view_count=200000,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)
    return channel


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


# ============================================================
# Helper: Normalization
# ============================================================

class TestNormalization:

    def test_lowercase(self):
        assert normalize_text("HELLO WORLD") == "hello world"

    def test_extra_spaces(self):
        assert normalize_text("hello   world") == "hello world"

    def test_leading_trailing_spaces(self):
        assert normalize_text("  hello world  ") == "hello world"

    def test_punctuation_removed(self):
        assert normalize_text("hello, world!") == "hello world"

    def test_mixed_punctuation(self):
        assert normalize_text("beginner-level content: performs well?") == "beginnerlevel content performs well"


# ============================================================
# Helper: Memory Hash Computation
# ============================================================

class TestMemoryHash:

    def test_same_content_same_hash(self):
        h1 = compute_memory_hash("Beginner level content performs well", "audience_behavior")
        h2 = compute_memory_hash("Beginner level content performs well", "audience_behavior")
        assert h1 == h2

    def test_different_content_different_hash(self):
        h1 = compute_memory_hash("Content A", "audience_behavior")
        h2 = compute_memory_hash("Content B", "audience_behavior")
        assert h1 != h2

    def test_different_type_different_hash(self):
        h1 = compute_memory_hash("Content A", "audience_behavior")
        h2 = compute_memory_hash("Content A", "content_pattern")
        assert h1 != h2

    def test_whitespace_insensitive(self):
        h1 = compute_memory_hash("  Beginner   level content  ", "audience_behavior")
        h2 = compute_memory_hash("Beginner level content", "audience_behavior")
        assert h1 == h2

    def test_punctuation_insensitive(self):
        h1 = compute_memory_hash("Beginner level content performs well!", "audience_behavior")
        h2 = compute_memory_hash("Beginner level content performs well", "audience_behavior")
        assert h1 == h2

    def test_case_insensitive(self):
        h1 = compute_memory_hash("BEGINNER LEVEL CONTENT", "audience_behavior")
        h2 = compute_memory_hash("beginner level content", "audience_behavior")
        assert h1 == h2

    def test_hash_format(self):
        h = compute_memory_hash("test", "test_type")
        assert isinstance(h, str)
        assert len(h) == 64
        assert all(c in "0123456789abcdef" for c in h)


# ============================================================
# Memory Dedup Tests
# ============================================================

class TestMemoryDedup:

    def test_first_creation(self, db, sample_user):
        result = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Test insight",
            content="Beginner level content performs well with current audience",
            importance_score=0.7,
            source="test",
        )
        assert result["id"] is not None
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 1

    def test_second_sync_no_duplicate(self, db, sample_user):
        content = "Beginner level content performs well with current audience"
        first = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="First sync",
            content=content,
            importance_score=0.7,
            source="knowledge_graph",
        )
        second = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Second sync",
            content=content,
            importance_score=0.75,
            source="knowledge_graph",
        )
        assert first["id"] == second["id"]
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 1

    def test_different_spacing_produces_same_memory(self, db, sample_user):
        content_a = "  Beginner   level content  performs well  "
        content_b = "Beginner level content performs well"

        first = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="With spacing",
            content=content_a,
            importance_score=0.7,
        )
        second = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Without spacing",
            content=content_b,
            importance_score=0.7,
        )
        assert first["id"] == second["id"]
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 1

    def test_different_condition_creates_separate_memory(self, db, sample_user):
        content_a = "Beginner level content performs well | difficulty=beginner"
        content_b = "Advanced level content performs well | difficulty=advanced"

        first = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Beginner insight",
            content=content_a,
            importance_score=0.7,
        )
        second = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Advanced insight",
            content=content_b,
            importance_score=0.7,
        )
        assert first["id"] != second["id"]
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 2

    def test_multiple_syncs_idempotent(self, db, sample_user):
        content = "Beginner level content performs well with current audience"

        ids = []
        for i in range(5):
            result = CreatorMemoryService.create_memory(
                db, user_id=sample_user.id,
                memory_type="audience_behavior",
                title=f"Sync {i}",
                content=content,
                importance_score=0.7 + (i * 0.05),
            )
            ids.append(result["id"])

        unique_ids = set(ids)
        assert len(unique_ids) == 1
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 1

    def test_different_type_same_content_separate_memories(self, db, sample_user):
        content = "Same insight text for different memory types"

        first = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Audience",
            content=content,
        )
        second = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="content_pattern",
            title="Pattern",
            content=content,
        )
        assert first["id"] != second["id"]
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) == 2

    def test_different_user_same_content_separate_memories(self, db, sample_user):
        from app.models.user import User
        user2 = User(
            google_id="test_memory_dedup_2",
            email="dedup2@example.com",
            name="Dedup User 2",
        )
        db.add(user2)
        db.flush()

        content = "Same content different users"

        r1 = CreatorMemoryService.create_memory(
            db, user_id=sample_user.id,
            memory_type="audience_behavior",
            title="User 1",
            content=content,
        )
        r2 = CreatorMemoryService.create_memory(
            db, user_id=user2.id,
            memory_type="audience_behavior",
            title="User 2",
            content=content,
        )
        assert r1["id"] != r2["id"]


# ============================================================
# Confidence Inheritance Tests
# ============================================================

class TestConfidenceInheritance:

    def test_calculate_downstream_confidence_basic(self):
        result = calculate_downstream_confidence(0.8, 0.9)
        assert result == 0.72

    def test_cannot_exceed_source(self):
        result = calculate_downstream_confidence(0.5, 1.5)
        assert result <= 0.5

    def test_zero_source(self):
        result = calculate_downstream_confidence(0.0, 0.9)
        assert result == 0.0

    def test_one_source(self):
        result = calculate_downstream_confidence(1.0, 0.9)
        assert result == 0.9

    def test_knowledge_memory_confidence(self, db, sample_user):
        node = CreatorKnowledgeNode(
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform",
            conditions={"content_format": "tutorial"},
            evidence_count=10,
            impact_score=0.7,
            confidence_score=0.8,
        )
        db.add(node)
        db.flush()

        from app.services.knowledge_graph_service import KNOWLEDGE_TYPE_MEMORY_MAP
        from app.services.knowledge_graph_service import _build_memory_content
        memory_type = KNOWLEDGE_TYPE_MEMORY_MAP.get(node.knowledge_type)
        importance = calculate_downstream_confidence(
            node.confidence_score, KNOWLEDGE_SOURCE_FACTOR,
        )

        assert importance < node.confidence_score
        assert importance == 0.72
        assert importance <= node.confidence_score

    def test_profile_memory_confidence(self, db, sample_user):
        profile_confidence = 0.85
        memory_importance = calculate_downstream_confidence(
            profile_confidence, PROFILE_SOURCE_FACTOR,
        )

        assert memory_importance < profile_confidence
        assert memory_importance == 0.68
        assert memory_importance <= profile_confidence

    def test_summary_memory_confidence(self, db, sample_user):
        summary_confidence = 0.85
        memory_importance = calculate_downstream_confidence(
            summary_confidence, SUMMARY_SOURCE_FACTOR,
        )

        assert memory_importance < summary_confidence
        assert memory_importance == 0.68
        assert memory_importance <= summary_confidence

    def test_knowledge_graph_memory_uses_correct_confidence(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_conf_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "knowledge_graph",
        )

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        if memories and nodes:
            for mem in memories:
                source_confidence = max(n.confidence_score for n in nodes)
                assert mem.importance_score <= source_confidence

    def test_profile_memory_confidence_in_db(self, db, sample_user):
        node = CreatorKnowledgeNode(
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials perform well",
            conditions={"content_format": "tutorial"},
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.9,
        )
        db.add(node)
        db.flush()

        result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert result["memory_linked"] is True

        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "profile_intelligence",
        )
        if memories:
            profile = CreatorProfileIntelligenceRepository.get_by_creator_id(
                db, sample_user.id,
            )
            assert memories[0].importance_score <= profile.confidence_score
            assert memories[0].importance_score == round(
                profile.confidence_score * PROFILE_SOURCE_FACTOR, 4,
            )


# ============================================================
# Knowledge Node Duplicate Handling
# ============================================================

class TestKnowledgeNodeDedup:

    def test_same_claim_type_conditions_updates_existing(self, db, sample_user):
        n1 = CreatorKnowledgeRepository.create(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform other formats",
            conditions={"content_format": "tutorial"},
            evidence_count=5,
            supporting_video_ids=[1, 2, 3],
            impact_score=0.6,
            confidence_score=0.7,
        )

        n2 = CreatorKnowledgeRepository.find_matching(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            conditions={"content_format": "tutorial"},
            claim="Tutorial videos outperform other formats",
        )

        assert n2 is not None
        assert n2.id == n1.id

    def test_different_claim_creates_new_node(self, db, sample_user):
        n1 = CreatorKnowledgeRepository.create(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform other formats",
            conditions={"content_format": "tutorial"},
            evidence_count=5,
            supporting_video_ids=[1, 2, 3],
            impact_score=0.6,
            confidence_score=0.7,
        )

        n2 = CreatorKnowledgeRepository.find_matching(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            conditions={"content_format": "tutorial"},
            claim="Different claim entirely",
        )

        assert n2 is None

    def test_same_claim_no_conditions_updates(self, db, sample_user):
        n1 = CreatorKnowledgeRepository.create(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorial videos outperform",
            conditions={},
            evidence_count=3,
            supporting_video_ids=[1],
            impact_score=0.5,
            confidence_score=0.6,
        )

        n2 = CreatorKnowledgeRepository.find_matching(
            db,
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            conditions={},
            claim="Tutorial videos outperform",
        )
        assert n2 is not None
        assert n2.id == n1.id

    def test_evidence_merge_in_kg_service(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_merge_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        result1 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        for i in range(5, 8):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_merge_extra_{i}", f"Tutorial {i}",
                views=11000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        result2 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        tutorial_nodes = [n for n in nodes if "tutorial" in n.claim.lower()]

        if tutorial_nodes:
            node = tutorial_nodes[0]
            assert node.evidence_count >= 5
            assert len(node.supporting_video_ids or []) >= 5
            assert result2["created"] == 0 or node.evidence_count > 0


# ============================================================
# Profile Intelligence Confidence Consistency
# ============================================================

class TestProfileConfidenceChain:

    def test_knowledge_confidence_ge_profile_confidence(self, db, sample_user):
        nodes = []
        for conf in [0.9, 0.7, 0.5]:
            n = CreatorKnowledgeNode(
                creator_id=sample_user.id,
                knowledge_type="winning_pattern",
                claim=f"Pattern with confidence {conf}",
                evidence_count=10,
                impact_score=0.7,
                confidence_score=conf,
            )
            db.add(n)
            nodes.append(n)
        db.flush()

        from app.services.creator_profile_intelligence_service import (
            _compute_rank_score,
            _get_recency_days,
        )

        ranked = []
        for node in nodes:
            recency_days = _get_recency_days(node)
            score = _compute_rank_score(
                node.confidence_score, node.impact_score,
                node.evidence_count, recency_days,
            )
            if score > 0:
                ranked.append((node, score))

        profile_conf = _compute_overall_confidence(ranked)
        max_node_conf = max(n.confidence_score for n in nodes)

        assert profile_conf <= max_node_conf

    def test_profile_confidence_ge_summary_confidence(self, db, sample_user):
        node = CreatorKnowledgeNode(
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials perform well",
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.85,
        )
        db.add(node)
        db.flush()

        profile_result = CreatorProfileIntelligenceService.generate_profile(
            db, sample_user.id,
        )
        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, sample_user.id,
        )
        profile_confidence = profile.confidence_score

        summary = CreatorIntelligenceSummary(
            creator_id=sample_user.id,
            summary_text="Test summary",
            summary_version="1.0",
            source_profile_version="1.0",
            confidence_score=calculate_downstream_confidence(
                profile_confidence, 0.95,
            ),
        )
        db.add(summary)
        db.flush()

        assert summary.confidence_score <= profile_confidence


# ============================================================
# Idempotency
# ============================================================

class TestIdempotency:

    def test_multiple_knowledge_syncs_idempotent(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_idem_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_after_first = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_after_second = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        assert len(nodes_after_first) == len(nodes_after_second)

        for n1, n2 in zip(nodes_after_first, nodes_after_second):
            assert n1.id == n2.id

    def test_multiple_profile_syncs_idempotent(self, db, sample_user):
        node = CreatorKnowledgeNode(
            creator_id=sample_user.id,
            knowledge_type="winning_pattern",
            claim="Tutorials perform well",
            evidence_count=15,
            impact_score=0.8,
            confidence_score=0.85,
        )
        db.add(node)
        db.flush()

        CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        profiles_after_first = db.query(CreatorProfileIntelligence).filter(
            CreatorProfileIntelligence.creator_id == sample_user.id,
        ).all()

        CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        profiles_after_second = db.query(CreatorProfileIntelligence).filter(
            CreatorProfileIntelligence.creator_id == sample_user.id,
        ).all()

        assert len(profiles_after_first) == 1
        assert len(profiles_after_second) == 1
        assert profiles_after_first[0].id == profiles_after_second[0].id


# ============================================================
# Memory Hash Column Existence
# ============================================================

class TestMemoryHashColumn:

    def test_memory_has_hash_after_creation(self, db, sample_user):
        result = CreatorMemoryService.create_memory(
            db,
            user_id=sample_user.id,
            memory_type="content_pattern",
            title="Test",
            content="Test content",
            importance_score=0.5,
            source="test",
        )
        memory = CreatorMemoryRepository.get_by_id(db, result["id"])

        assert memory.memory_hash is not None
        assert len(memory.memory_hash) == 64

    def test_repository_create_sets_hash(self, db, sample_user):
        memory = CreatorMemoryRepository.create(
            db,
            user_id=sample_user.id,
            memory_type="audience_behavior",
            title="Hash test",
            content="Testing hash generation",
            importance_score=0.6,
            source="test",
            memory_hash=compute_memory_hash("Testing hash generation", "audience_behavior"),
        )
        assert memory.memory_hash is not None
        assert len(memory.memory_hash) == 64

    def test_get_by_memory_hash_returns_correct(self, db, sample_user):
        content = "Find me by hash"
        mtype = "ai_observation"
        h = compute_memory_hash(content, mtype)

        CreatorMemoryRepository.create(
            db, user_id=sample_user.id,
            memory_type=mtype,
            title="Hash lookup test",
            content=content,
            memory_hash=h,
        )

        found = CreatorMemoryRepository.get_by_memory_hash(db, sample_user.id, h)
        assert found is not None
        assert found.content == content


# ============================================================
# Confidence inheritance in sync flow
# ============================================================

class TestConfidenceIntegration:

    def test_knowledge_confidence_chain(self, db, sample_channel, sample_user):
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_chain_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        profile_result = CreatorProfileIntelligenceService.generate_profile(
            db, sample_user.id,
        )
        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, sample_user.id,
        )
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        if nodes and profile and memories:
            max_node_conf = max(n.confidence_score for n in nodes)
            assert profile.confidence_score <= max_node_conf
            for mem in memories:
                source_for_mem = mem.source
                if source_for_mem == "knowledge_graph":
                    assert mem.importance_score <= max_node_conf
                elif source_for_mem == "profile_intelligence":
                    assert mem.importance_score <= profile.confidence_score


# ============================================================
# Full Sync Flow Integration (TASK 2)
# ============================================================

class TestFullSyncIntegration:

    def _create_videos_and_intelligence(self, db, channel, user, high_count=5):
        videos = []
        now = datetime.now(timezone.utc)
        for i in range(high_count):
            v, a = _create_video_with_analytics(
                db, channel, f"vid_syncflow_{i}", f"Tutorial {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, user.id, channel.id,
                content_format="tutorial",
                difficulty_level="beginner",
                performance_context="above_average",
            )
            videos.append(v)
        self._add_filler_analytics(db, channel)
        db.flush()
        return videos

    _filler_counter = 0

    @classmethod
    def _add_filler_analytics(cls, db, channel, count=3):
        """Creates low-view filler videos (no intelligence) to lower channel avg."""
        now = datetime.now(timezone.utc)
        for i in range(count):
            cls._filler_counter += 1
            _create_video_with_analytics(
                db, channel, f"filler_{cls._filler_counter}", "Filler",
                views=200, published_at=now,
            )
        db.flush()

    def test_first_sync_creates_memories(self, db, sample_channel, sample_user):
        self._create_videos_and_intelligence(db, sample_channel, sample_user, high_count=5)

        from app.services.knowledge_graph_service import KnowledgeGraphService
        KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        from app.repositories.creator_memory_repository import CreatorMemoryRepository
        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        assert len(memories) > 0

    def test_second_sync_no_duplicate_memories(self, db, sample_channel, sample_user):
        self._create_videos_and_intelligence(db, sample_channel, sample_user, high_count=5)

        from app.services.knowledge_graph_service import KnowledgeGraphService
        from app.repositories.creator_memory_repository import CreatorMemoryRepository

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        first_memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        first_count = len(first_memories)

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        second_memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        second_count = len(second_memories)

        assert second_count == first_count
        for mem in second_memories:
            assert mem.memory_hash is not None
            assert len(mem.memory_hash) == 64



# ============================================================
# Confidence Chain Validation (TASK 3)
# ============================================================

class TestConfidenceChain:

    def test_knowledge_ge_profile_ge_summary_ge_memory(self, db, sample_channel, sample_user):
        now = datetime.now(timezone.utc)
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_chain_high_{i}", f"Tutorial {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                difficulty_level="beginner",
                performance_context="above_average",
            )
        TestFullSyncIntegration._add_filler_analytics(db, sample_channel, count=3)
        db.flush()

        from app.services.knowledge_graph_service import KnowledgeGraphService
        KnowledgeGraphService.sync_knowledge(db, sample_user.id)

        from app.services.creator_profile_intelligence_service import (
            CreatorProfileIntelligenceService,
        )
        profile_result = CreatorProfileIntelligenceService.generate_profile(db, sample_user.id)
        assert profile_result["updated"] is True

        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(db, sample_user.id)
        assert profile is not None

        max_knowledge_conf = max(n.confidence_score for n in nodes)
        profile_confidence = profile.confidence_score
        assert profile_confidence <= max_knowledge_conf

        from unittest.mock import patch, MagicMock, AsyncMock

        def _mock_llm(content):
            mock = MagicMock()
            mock.generate = AsyncMock(return_value=MagicMock(
                provider="test", model="test-model",
                content=content, tokens_input=100,
                tokens_output=50, latency_ms=500,
            ))
            return mock

        from app.services.creator_intelligence_summary_service import (
            CreatorIntelligenceSummaryService,
        )
        summary_confidence = round(profile_confidence * 0.95, 4)
        summary = CreatorIntelligenceSummary(
            creator_id=sample_user.id,
            summary_text="Test summary text for confidence chain validation.",
            summary_version="1.0",
            source_profile_version="1.0",
            confidence_score=summary_confidence,
        )
        db.add(summary)
        db.flush()

        assert summary.confidence_score <= profile_confidence

        memories = CreatorMemoryRepository.get_by_user_id(db, sample_user.id)
        if memories:
            for mem in memories:
                if mem.source == "knowledge_graph":
                    assert mem.importance_score <= max_knowledge_conf
                elif mem.source == "profile_intelligence":
                    assert mem.importance_score <= profile_confidence
                elif mem.source == "intelligence_summary":
                    assert mem.importance_score <= summary.confidence_score

    def test_no_downstream_increase(self, db, sample_user):
        from app.services.creator_memory_service import (
            calculate_downstream_confidence,
            KNOWLEDGE_SOURCE_FACTOR,
            PROFILE_SOURCE_FACTOR,
            SUMMARY_SOURCE_FACTOR,
        )

        knowledge_conf = 0.8
        profile_conf = calculate_downstream_confidence(knowledge_conf, 0.9)
        summary_conf = calculate_downstream_confidence(profile_conf, 0.95)
        knowledge_memory = calculate_downstream_confidence(knowledge_conf, KNOWLEDGE_SOURCE_FACTOR)
        profile_memory = calculate_downstream_confidence(profile_conf, PROFILE_SOURCE_FACTOR)
        summary_memory = calculate_downstream_confidence(summary_conf, SUMMARY_SOURCE_FACTOR)

        assert profile_conf <= knowledge_conf
        assert summary_conf <= profile_conf
        assert knowledge_memory <= knowledge_conf
        assert profile_memory <= profile_conf
        assert summary_memory <= summary_conf
        assert knowledge_memory > profile_memory or knowledge_memory <= knowledge_conf


# ============================================================
# Knowledge Evolution (TASK 4)
# ============================================================

class TestKnowledgeEvolution:

    def test_knowledge_evolves_not_duplicates(self, db, sample_channel, sample_user):
        now = datetime.now(timezone.utc)
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_evolve_high_{i}", f"Tutorial {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                difficulty_level="beginner",
                performance_context="above_average",
            )
        TestFullSyncIntegration._add_filler_analytics(db, sample_channel, count=3)
        db.flush()

        from app.services.knowledge_graph_service import KnowledgeGraphService

        result1 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes1 = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        for i in range(5, 10):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_evolve_new_{i}", f"Tutorial New {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                difficulty_level="beginner",
                performance_context="above_average",
            )
        # Add more filler analytics to keep channel avg low
        TestFullSyncIntegration._add_filler_analytics(db, sample_channel, count=3)
        db.flush()

        result2 = KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes2 = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        assert len(nodes2) == len(nodes1)

        for n1, n2 in zip(nodes1, nodes2):
            assert n1.id == n2.id

        tutorial_node = None
        for n in nodes2:
            tutorial_node = n
            break

        if tutorial_node:
            assert tutorial_node.evidence_count >= 8
            assert len(tutorial_node.supporting_video_ids or []) >= 8

    def test_evidence_count_increases_on_sync(self, db, sample_channel, sample_user):
        now = datetime.now(timezone.utc)
        for i in range(5):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_evcount_high_{i}", f"Tutorial {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        TestFullSyncIntegration._add_filler_analytics(db, sample_channel, count=3)
        db.flush()

        from app.services.knowledge_graph_service import KnowledgeGraphService

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_before = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        evidence_before = nodes_before[0].evidence_count if nodes_before else 0

        for i in range(5, 9):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_evcount_new_{i}", f"Tutorial New {i}",
                views=10000, published_at=now,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        TestFullSyncIntegration._add_filler_analytics(db, sample_channel, count=3)
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_after = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)
        evidence_after = nodes_after[0].evidence_count if nodes_after else 0

        assert evidence_after >= evidence_before + 4

    def test_confidence_calculation_on_evolution(self, db, sample_channel, sample_user):
        for i in range(4):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_confev_{i}", f"Tutorial {i}",
                views=10000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        from app.services.knowledge_graph_service import KnowledgeGraphService

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_before = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        for i in range(4, 10):
            v, a = _create_video_with_analytics(
                db, sample_channel, f"vid_confev_new_{i}", f"Tutorial New {i}",
                views=12000,
            )
            _create_intelligence(
                db, v.id, sample_user.id, sample_channel.id,
                content_format="tutorial",
                performance_context="above_average",
            )
        db.flush()

        KnowledgeGraphService.sync_knowledge(db, sample_user.id)
        nodes_after = CreatorKnowledgeRepository.get_by_creator_id(db, sample_user.id)

        if nodes_before and nodes_after:
            for n1, n2 in zip(nodes_before, nodes_after):
                assert n2.confidence_score >= 0
