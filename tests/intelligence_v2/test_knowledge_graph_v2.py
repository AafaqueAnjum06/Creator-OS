from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.knowledge_graph_edge import KnowledgeGraphEdge
from app.repositories.intelligence_v2.knowledge_graph_edge_repository import (
    KnowledgeGraphEdgeRepository,
)
from app.services.intelligence_v2.knowledge_graph_v2_service import (
    KnowledgeGraphV2Service,
)

# ============================================================
# KnowledgeGraphEdge Model
# ============================================================

class TestKnowledgeGraphEdgeModel:

    def test_create_edge(self, db, sample_user):
        edge = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic",
            source_id="tutorials",
            target_type="video",
            target_id="42",
            relationship_type="covers",
            strength=0.8,
            confidence=0.9,
            metadata_json={"count": 5},
        )
        db.add(edge)
        db.flush()
        db.refresh(edge)

        assert edge.id is not None
        assert edge.creator_id == sample_user.id
        assert edge.source_type == "topic"
        assert edge.source_id == "tutorials"
        assert edge.target_type == "video"
        assert edge.target_id == "42"
        assert edge.relationship_type == "covers"
        assert edge.strength == 0.8
        assert edge.confidence == 0.9
        assert edge.metadata_json == {"count": 5}

    def test_edge_nullable_metadata(self, db, sample_user):
        edge = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic",
            source_id="test",
            target_type="video",
            target_id="1",
            relationship_type="covers",
        )
        db.add(edge)
        db.flush()
        db.refresh(edge)
        assert edge.metadata_json is None

    def test_edge_requires_source_node_id_nullable(self, db, sample_user):
        edge = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic",
            source_id="test",
            target_type="video",
            target_id="1",
            relationship_type="covers",
        )
        db.add(edge)
        db.flush()
        db.refresh(edge)
        assert edge.source_node_id is None

    def test_edge_creator_isolation(self, db, sample_user):
        edge1 = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic", source_id="a",
            target_type="video", target_id="1",
            relationship_type="covers",
        )
        edge2 = KnowledgeGraphEdge(
            creator_id=sample_user.id + 999,
            source_type="topic", source_id="b",
            target_type="video", target_id="2",
            relationship_type="covers",
        )
        db.add_all([edge1, edge2])
        db.flush()
        edges = db.query(KnowledgeGraphEdge).filter(
            KnowledgeGraphEdge.creator_id == sample_user.id,
        ).all()
        assert len(edges) == 1
        assert edges[0].source_id == "a"

    def test_edge_indexes(self):
        assert hasattr(KnowledgeGraphEdge, "creator_id")
        assert hasattr(KnowledgeGraphEdge, "source_type")
        assert hasattr(KnowledgeGraphEdge, "source_id")
        assert hasattr(KnowledgeGraphEdge, "target_type")
        assert hasattr(KnowledgeGraphEdge, "target_id")
        assert hasattr(KnowledgeGraphEdge, "relationship_type")


# ============================================================
# KnowledgeGraphEdge Repository
# ============================================================

class TestKnowledgeGraphEdgeRepository:

    def _create_edges(self, db, creator_id, count=3):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        edges = []
        for i in range(count):
            e = KnowledgeGraphEdge(
                creator_id=creator_id,
                source_type="topic",
                source_id=f"topic_{i}",
                target_type="video",
                target_id=str(100 + i),
                relationship_type="covers",
                strength=0.5 + i * 0.1,
                confidence=0.6 + i * 0.1,
                created_at=now,
                updated_at=now,
            )
            db.add(e)
            edges.append(e)
        db.flush()
        for e in edges:
            db.refresh(e)
        return edges

    def test_bulk_create(self, db, sample_user):
        edges_data = [
            {
                "source_type": "topic",
                "source_id": "test_topic",
                "target_type": "video",
                "target_id": "1",
                "relationship_type": "covers",
                "strength": 0.8,
                "confidence": 0.9,
                "metadata": {"count": 3},
            },
            {
                "source_type": "topic",
                "source_id": "test_topic",
                "target_type": "video",
                "target_id": "2",
                "relationship_type": "covers",
                "strength": 0.6,
                "confidence": 0.7,
            },
        ]
        count = KnowledgeGraphEdgeRepository.bulk_create(
            db=db, creator_id=sample_user.id, edges=edges_data,
        )
        assert count == 2
        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 2

    def test_delete_by_creator_id(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        deleted = KnowledgeGraphEdgeRepository.delete_by_creator_id(db, sample_user.id)
        assert deleted == 3
        remaining = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(remaining) == 0

    def test_get_outgoing_edges(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        outgoing = KnowledgeGraphEdgeRepository.get_outgoing_edges(
            db, sample_user.id, "topic", "topic_0",
        )
        assert len(outgoing) == 1
        assert outgoing[0].source_id == "topic_0"

    def test_get_outgoing_edges_with_type_filter(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        outgoing = KnowledgeGraphEdgeRepository.get_outgoing_edges(
            db, sample_user.id, "topic", "topic_0",
            relationship_type="covers",
        )
        assert len(outgoing) == 1
        no_match = KnowledgeGraphEdgeRepository.get_outgoing_edges(
            db, sample_user.id, "topic", "topic_0",
            relationship_type="competes_with",
        )
        assert len(no_match) == 0

    def test_get_incoming_edges(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        incoming = KnowledgeGraphEdgeRepository.get_incoming_edges(
            db, sample_user.id, "video", "100",
        )
        assert len(incoming) == 1
        assert incoming[0].target_id == "100"

    def test_get_edges_between(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        between = KnowledgeGraphEdgeRepository.get_edges_between(
            db, sample_user.id,
            source_type="topic", source_id="topic_0",
            target_type="video", target_id="100",
        )
        assert len(between) == 1

    def test_get_all_edges_for_creator(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=3)
        all_edges = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(all_edges) == 3

    def test_creator_isolation_in_repo(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=2)
        self._create_edges(db, 99999, count=1)
        all_for_user = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(all_for_user) == 2

    def test_get_distinct_source_types(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=2)
        types = KnowledgeGraphEdgeRepository.get_distinct_source_types(db, sample_user.id)
        assert "topic" in types

    def test_get_distinct_relationship_types(self, db, sample_user):
        self._create_edges(db, sample_user.id, count=2)
        types = KnowledgeGraphEdgeRepository.get_distinct_relationship_types(db, sample_user.id)
        assert "covers" in types

    def test_duplicate_edge_via_direct_insert_raises(self, db, sample_user):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        e1 = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic", source_id="test",
            target_type="video", target_id="1",
            relationship_type="covers",
            strength=0.5, confidence=0.6,
            created_at=now, updated_at=now,
        )
        db.add(e1)
        db.flush()
        e2 = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic", source_id="test",
            target_type="video", target_id="1",
            relationship_type="covers",
            strength=0.9, confidence=0.9,
            created_at=now, updated_at=now,
        )
        with pytest.raises(Exception):
            db.add(e2)
            db.flush()

    def test_bulk_create_rejects_duplicates(self, db, sample_user):
        edges_data = [
            {
                "source_type": "topic", "source_id": "dup",
                "target_type": "video", "target_id": "1",
                "relationship_type": "covers",
                "strength": 0.5, "confidence": 0.5,
            },
            {
                "source_type": "topic", "source_id": "dup",
                "target_type": "video", "target_id": "1",
                "relationship_type": "covers",
                "strength": 0.9, "confidence": 0.9,
            },
        ]
        with pytest.raises(Exception):
            KnowledgeGraphEdgeRepository.bulk_create(
                db=db, creator_id=sample_user.id, edges=edges_data,
            )

    def test_duplicate_across_two_creators_allowed(self, db, sample_user):
        from app.models.user import User
        user2 = User(google_id="dup_test", email="dup@test.com", name="Dup")
        db.add(user2)
        db.flush()

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        e1 = KnowledgeGraphEdge(
            creator_id=sample_user.id,
            source_type="topic", source_id="same",
            target_type="video", target_id="1",
            relationship_type="covers",
            created_at=now, updated_at=now,
        )
        e2 = KnowledgeGraphEdge(
            creator_id=user2.id,
            source_type="topic", source_id="same",
            target_type="video", target_id="1",
            relationship_type="covers",
            created_at=now, updated_at=now,
        )
        db.add_all([e1, e2])
        db.flush()
        assert e1.id is not None
        assert e2.id is not None


# ============================================================
# Concurrency Lock
# ============================================================

class TestConcurrencyLock:

    def test_acquire_creator_lock_noop_on_sqlite(self, db, sample_user):
        KnowledgeGraphV2Service._acquire_creator_lock(db, sample_user.id)

    def test_acquire_creator_lock_calls_pg_advisory_on_postgres(self, sample_user):
        mock_db = MagicMock()
        mock_db.bind.dialect.name = "postgresql"
        KnowledgeGraphV2Service._acquire_creator_lock(mock_db, sample_user.id)
        mock_db.execute.assert_called_once()
        call_args = mock_db.execute.call_args[0][0]
        assert "pg_advisory_xact_lock" in str(call_args)

    def test_acquire_creator_lock_skipped_on_non_postgres(self, sample_user):
        mock_db = MagicMock()
        mock_db.bind.dialect.name = "sqlite"
        KnowledgeGraphV2Service._acquire_creator_lock(mock_db, sample_user.id)
        mock_db.execute.assert_not_called()


# ============================================================
# KnowledgeGraphV2Service - Edge Persistence
# ============================================================

class TestKnowledgeGraphV2ServiceEdgePersistence:

    def test_persist_edges_expands_target_ids(self, db, sample_user):
        relationships = [
            {
                "source_type": "topic",
                "source_id": "tutorials",
                "target_type": "video",
                "target_ids": ["1", "2", "3"],
                "relationship_type": "covers",
                "strength": 0.8,
                "confidence": 0.9,
                "metadata": {"count": 3},
            },
        ]
        count = KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=relationships,
        )
        assert count == 3
        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 3
        target_ids = sorted([e.target_id for e in stored])
        assert target_ids == ["1", "2", "3"]

    def test_persist_edges_does_not_mutate_input(self, db, sample_user):
        relationships = [
            {
                "source_type": "topic",
                "source_id": "test",
                "target_type": "video",
                "target_ids": ["1"],
                "relationship_type": "covers",
                "strength": 0.8,
                "confidence": 0.9,
            },
        ]
        original = dict(relationships[0])
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=relationships,
        )
        assert relationships[0] == original
        assert "target_ids" in relationships[0]

    def test_persist_edges_replaces_previous(self, db, sample_user):
        old_rel = [{
            "source_type": "topic", "source_id": "old",
            "target_type": "video", "target_ids": ["1"],
            "relationship_type": "covers",
            "strength": 0.5, "confidence": 0.5,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=old_rel,
        )
        new_rel = [{
            "source_type": "topic", "source_id": "new",
            "target_type": "video", "target_ids": ["2"],
            "relationship_type": "covers",
            "strength": 0.9, "confidence": 0.9,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=new_rel,
        )
        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 1
        assert stored[0].source_id == "new"

    def test_persist_edges_empty_relationships(self, db, sample_user):
        count = KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=[],
        )
        assert count == 0

    def test_persist_edges_rejects_duplicate_target_ids(self, db, sample_user):
        initial = [{
            "source_type": "topic", "source_id": "preserved",
            "target_type": "video", "target_ids": ["keep_me"],
            "relationship_type": "covers",
            "strength": 0.5, "confidence": 0.5,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=initial,
        )

        duplicate = [{
            "source_type": "topic", "source_id": "bad",
            "target_type": "video", "target_ids": ["1", "1"],
            "relationship_type": "covers",
            "strength": 0.9, "confidence": 0.9,
        }]
        with pytest.raises(Exception):
            KnowledgeGraphV2Service._persist_edges(
                db=db, creator_id=sample_user.id, relationships=duplicate,
            )

        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 1
        assert stored[0].source_id == "preserved"

    def test_persist_edges_atomic_preserves_old_on_failure(self, db, sample_user):
        initial = [{
            "source_type": "topic", "source_id": "preserved",
            "target_type": "video", "target_ids": ["keep_me"],
            "relationship_type": "covers",
            "strength": 0.9, "confidence": 0.9,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=initial,
        )

        failing = [{
            "target_type": "video", "target_ids": ["x"],
            "relationship_type": "covers",
            "strength": 0.5, "confidence": 0.5,
        }]
        with pytest.raises(Exception):
            KnowledgeGraphV2Service._persist_edges(
                db=db, creator_id=sample_user.id, relationships=failing,
            )

        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 1
        assert stored[0].source_id == "preserved"

    def test_persist_edges_atomic_clears_old_on_success(self, db, sample_user):
        initial = [{
            "source_type": "topic", "source_id": "toBeReplaced",
            "target_type": "video", "target_ids": ["old"],
            "relationship_type": "covers",
            "strength": 0.3, "confidence": 0.3,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=initial,
        )

        replacement = [{
            "source_type": "topic", "source_id": "replacement",
            "target_type": "video", "target_ids": ["new"],
            "relationship_type": "covers",
            "strength": 0.9, "confidence": 0.9,
        }]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=replacement,
        )

        stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
        assert len(stored) == 1
        assert stored[0].source_id == "replacement"
        assert stored[0].target_id == "new"

    def test_persist_edges_rejects_invalid_source_type(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid source_type"):
            KnowledgeGraphV2Service._persist_edges(
                db=db, creator_id=sample_user.id, relationships=[
                    {"source_type": "nonexistent", "source_id": "x", "target_type": "video", "target_ids": ["1"], "relationship_type": "covers", "strength": 0.5, "confidence": 0.5},
                ],
            )

    def test_persist_edges_rejects_invalid_target_type(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid target_type"):
            KnowledgeGraphV2Service._persist_edges(
                db=db, creator_id=sample_user.id, relationships=[
                    {"source_type": "topic", "source_id": "x", "target_type": "nonexistent", "target_ids": ["1"], "relationship_type": "covers", "strength": 0.5, "confidence": 0.5},
                ],
            )

    def test_persist_edges_rejects_invalid_relationship_type(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid relationship_type"):
            KnowledgeGraphV2Service._persist_edges(
                db=db, creator_id=sample_user.id, relationships=[
                    {"source_type": "topic", "source_id": "x", "target_type": "video", "target_ids": ["1"], "relationship_type": "nonexistent", "strength": 0.5, "confidence": 0.5},
                ],
            )


# ============================================================
# KnowledgeGraphV2Service - traverse_graph
# ============================================================

class TestTraverseGraph:

    def _create_chain(self, db, creator_id):
        edges_data = [
            {"source_type": "topic", "source_id": "root", "target_type": "topic", "target_ids": ["child_a"], "relationship_type": "evolves_into", "strength": 0.9, "confidence": 0.9},
            {"source_type": "topic", "source_id": "child_a", "target_type": "topic", "target_ids": ["child_b"], "relationship_type": "evolves_into", "strength": 0.8, "confidence": 0.8},
            {"source_type": "topic", "source_id": "child_b", "target_type": "video", "target_ids": ["vid_1"], "relationship_type": "covers", "strength": 0.7, "confidence": 0.7},
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=creator_id, relationships=edges_data,
        )

    def test_traverse_returns_path(self, db, sample_user):
        self._create_chain(db, sample_user.id)
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="root", max_depth=3,
        )
        assert len(results) >= 2
        types_found = {r["entity_type"] for r in results}
        assert "topic" in types_found

    def test_traverse_zero_max_depth(self, db, sample_user):
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="nonexistent", max_depth=0,
        )
        assert results == []

    def test_traverse_no_edges(self, db, sample_user):
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="ghost", max_depth=2,
        )
        assert results == []

    def test_traverse_max_depth_respected(self, db, sample_user):
        self._create_chain(db, sample_user.id)
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="root", max_depth=1,
        )
        max_depth_found = max(r["depth"] for r in results)
        assert max_depth_found <= 1

    def _create_equal_confidence_branch(self, db, creator_id):
        edges_data = [
            {"source_type": "topic", "source_id": "root", "target_type": "topic", "target_ids": ["a", "b", "c"], "relationship_type": "evolves_into", "strength": 0.9, "confidence": 1.0},
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=creator_id, relationships=edges_data,
        )

    def test_traverse_deterministic_order_with_equal_confidence(self, db, sample_user):
        self._create_equal_confidence_branch(db, sample_user.id)
        r1 = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="root", max_depth=1,
        )
        r2 = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="root", max_depth=1,
        )
        target_ids_1 = [r["entity_id"] for r in r1]
        target_ids_2 = [r["entity_id"] for r in r2]
        assert target_ids_1 == target_ids_2

    def _create_cycle_graph(self, db, creator_id):
        edges_data = [
            {"source_type": "topic", "source_id": "a", "target_type": "topic", "target_ids": ["b"], "relationship_type": "relates", "strength": 0.9, "confidence": 0.9},
            {"source_type": "topic", "source_id": "b", "target_type": "topic", "target_ids": ["c"], "relationship_type": "relates", "strength": 0.8, "confidence": 0.8},
            {"source_type": "topic", "source_id": "c", "target_type": "topic", "target_ids": ["a"], "relationship_type": "relates", "strength": 0.7, "confidence": 0.7},
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=creator_id, relationships=edges_data,
        )

    def test_traverse_with_cycle_terminates(self, db, sample_user):
        self._create_cycle_graph(db, sample_user.id)
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="a", max_depth=5,
        )
        assert len(results) >= 2
        entity_ids = [r["entity_id"] for r in results]
        assert len(entity_ids) == len(set(entity_ids))

    def _create_wide_graph(self, db, creator_id):
        target_ids = [str(i) for i in range(10)]
        edges_data = [
            {"source_type": "topic", "source_id": "hub", "target_type": "video", "target_ids": target_ids, "relationship_type": "covers", "strength": 0.5, "confidence": 0.5},
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=creator_id, relationships=edges_data,
        )

    def test_traverse_edge_limit(self, db, sample_user):
        self._create_wide_graph(db, sample_user.id)
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="hub", max_depth=1,
            edge_limit=3,
        )
        assert len(results) == 3

    def test_traverse_max_nodes(self, db, sample_user):
        edges_data = [
            {"source_type": "topic", "source_id": f"n{i}", "target_type": "topic", "target_ids": [f"n{i+1}"], "relationship_type": "chain", "strength": 0.5, "confidence": 0.5}
            for i in range(20)
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=sample_user.id, relationships=edges_data,
        )
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="n0", max_depth=20,
            max_nodes=5,
        )
        assert len(results) <= 5

    def test_traverse_root_not_in_results(self, db, sample_user):
        self._create_chain(db, sample_user.id)
        results = KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="root", max_depth=3,
        )
        assert all(r["entity_id"] != "root" for r in results)

    def test_traverse_invalid_entity_type_raises(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid entity_type"):
            KnowledgeGraphV2Service.traverse_graph(
                db=db, creator_id=sample_user.id,
                entity_type="nonexistent_type", entity_id="x", max_depth=1,
            )

    def test_traverse_max_depth_clamped_warning(self, db, sample_user, caplog):
        caplog.set_level("WARNING")
        KnowledgeGraphV2Service.traverse_graph(
            db=db, creator_id=sample_user.id,
            entity_type="topic", entity_id="x", max_depth=100,
        )
        assert any("clamped to 5" in r.message for r in caplog.records)


# ============================================================
# KnowledgeGraphV2Service - find_similar_entities
# ============================================================

class TestFindSimilarEntities:

    def _create_nodes(self, db, creator_id):
        for claim in [
            "Tutorial videos perform well with beginners",
            "Tutorial content drives high engagement",
            "Vlogging about daily life increases reach",
            "Short form content is trending upward",
        ]:
            node = CreatorKnowledgeNode(
                creator_id=creator_id,
                knowledge_type="winning_pattern",
                claim=claim,
                conditions={"content_format": "tutorial"},
                impact_score=0.5,
                confidence_score=0.8,
            )
            db.add(node)
        db.flush()

    def test_finds_similar_by_jaccard(self, db, sample_user):
        self._create_nodes(db, sample_user.id)
        results = KnowledgeGraphV2Service.find_similar_entities(
            db=db, creator_id=sample_user.id,
            entity_type="winning_pattern",
            entity_id="Tutorial videos perform well with beginners",
            limit=5,
        )
        assert len(results) >= 1
        assert all(r["similarity_score"] > 0 for r in results)
        assert results[0]["similarity_score"] >= results[-1]["similarity_score"]

    def test_no_duplicate_self(self, db, sample_user):
        self._create_nodes(db, sample_user.id)
        results = KnowledgeGraphV2Service.find_similar_entities(
            db=db, creator_id=sample_user.id,
            entity_type="winning_pattern",
            entity_id="Tutorial videos perform well with beginners",
            limit=5,
        )
        entity_ids = [r["entity_id"] for r in results]
        assert "Tutorial videos perform well with beginners" not in entity_ids

    def test_empty_when_no_nodes(self, db, sample_user):
        results = KnowledgeGraphV2Service.find_similar_entities(
            db=db, creator_id=sample_user.id,
            entity_type="winning_pattern",
            entity_id="Some random query",
            limit=5,
        )
        assert results == []


# ============================================================
# KnowledgeGraphV2Service - reason_over_graph
# ============================================================

class TestReasonOverGraph:

    def _create_reasoning_data(self, db, creator_id):
        relationships = [
            {"source_type": "topic", "source_id": "tutorials", "target_type": "format", "target_ids": ["tutorial"], "relationship_type": "performs_well_with", "strength": 0.9, "confidence": 0.85},
            {"source_type": "hook", "source_id": "storytelling", "target_type": "format", "target_ids": ["tutorial"], "relationship_type": "improves", "strength": 0.8, "confidence": 0.75},
            {"source_type": "format", "source_id": "tutorial", "target_type": "video", "target_ids": ["vid_1"], "relationship_type": "covers", "strength": 0.7, "confidence": 0.9},
        ]
        KnowledgeGraphV2Service._persist_edges(
            db=db, creator_id=creator_id, relationships=relationships,
        )

    def test_reason_by_source_type(self, db, sample_user):
        self._create_reasoning_data(db, sample_user.id)
        results = KnowledgeGraphV2Service.reason_over_graph(
            db=db, creator_id=sample_user.id, query="topic",
        )
        assert len(results) >= 1
        assert all(r["source_type"] == "topic" for r in results)

    def test_reason_by_relationship(self, db, sample_user):
        self._create_reasoning_data(db, sample_user.id)
        results = KnowledgeGraphV2Service.reason_over_graph(
            db=db, creator_id=sample_user.id, query="performs well improve",
        )
        assert len(results) >= 1

    def test_reason_empty_result(self, db, sample_user):
        results = KnowledgeGraphV2Service.reason_over_graph(
            db=db, creator_id=sample_user.id, query="nonexistent_xyz",
        )
        assert results == []

    def test_reason_empty_query(self, db, sample_user):
        self._create_reasoning_data(db, sample_user.id)
        results = KnowledgeGraphV2Service.reason_over_graph(
            db=db, creator_id=sample_user.id, query="",
        )
        assert results == []




# ============================================================
# KnowledgeGraphV2Service - _infer_relationships
# ============================================================

class TestInferRelationships:

    def _setup_channel(self, db, creator_id):
        from app.models.channel import Channel
        channel = Channel(
            youtube_channel_id=f"ch_{creator_id}_inf",
            title="Infer Channel", user_id=creator_id,
        )
        db.add(channel)
        db.flush()
        db.refresh(channel)
        return channel

    def _create_intelligence(self, db, channel, creator_id, video_num, topic, content_format=None, hook_type=None):
        from app.models.video import Video
        video = Video(
            channel_id=channel.id, title=f"Vid {video_num}",
            youtube_video_id=f"vi_yt_{creator_id}_{video_num}",
            published_at=datetime(2024, 1, 1),
        )
        db.add(video)
        db.flush()
        db.refresh(video)

        from app.models.video_intelligence import VideoIntelligence
        ti = VideoIntelligence(
            video_id=video.id, user_id=creator_id, channel_id=channel.id,
            topic=topic, content_format=content_format, hook_type=hook_type,
            confidence_score=0.9,
        )
        db.add(ti)
        db.flush()
        db.refresh(ti)

        from app.models.video_analytics import VideoAnalytics
        analytics = VideoAnalytics(video_id=video.id, views=500, likes=10, comments=1)
        db.add(analytics)
        db.flush()

        return ti

    def test_infer_relationships_uses_batched_query(self, db, sample_user):
        channel = self._setup_channel(db, sample_user.id)
        self._create_intelligence(db, channel, sample_user.id, 1, "tutorials", "tutorial", "storytelling")
        self._create_intelligence(db, channel, sample_user.id, 2, "tutorials", "tutorial", "storytelling")
        self._create_intelligence(db, channel, sample_user.id, 3, "vlogging", "vlog", "daily")

        from app.models.video_intelligence import VideoIntelligence
        intelligence = db.query(VideoIntelligence).filter(
            VideoIntelligence.user_id == sample_user.id,
        ).all()
        topics = KnowledgeGraphV2Service._extract_topics(intelligence)
        relationships = KnowledgeGraphV2Service._infer_relationships(
            db, sample_user.id, intelligence, [], topics,
        )

        assert len(relationships) >= 2
        rel_types = {r["relationship_type"] for r in relationships}
        assert "covers" in rel_types
        assert "performs_well_with" in rel_types

        covers_rels = [r for r in relationships if r["relationship_type"] == "covers"]
        for r in covers_rels:
            assert "avg_views" in r.get("metadata", {})

    def test_infer_relationships_empty_intelligence(self, db, sample_user):
        relationships = KnowledgeGraphV2Service._infer_relationships(
            db, sample_user.id, [], [], {},
        )
        assert relationships == []


# ============================================================
# KnowledgeGraphV2Service - build_and_sync integration
# ============================================================

class TestBuildAndSyncIntegration:

    def test_build_and_sync_returns_stats(self, db, sample_user):
        result = KnowledgeGraphV2Service.build_and_sync(db, sample_user.id)
        assert isinstance(result, dict)
        assert "nodes_created" in result
        assert "nodes_updated" in result
        assert "relationships_inferred" in result
        assert "edges_created" in result

    def test_build_and_sync_creates_edges(self, db, sample_user):
        with patch.object(KnowledgeGraphV2Service, '_infer_relationships', return_value=[
            {"source_type": "topic", "source_id": "test", "target_type": "video", "target_ids": ["1"], "relationship_type": "covers", "strength": 0.5, "confidence": 0.5},
        ]):
            result = KnowledgeGraphV2Service.build_and_sync(db, sample_user.id)
            assert result["edges_created"] == 1
            stored = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, sample_user.id)
            assert len(stored) == 1
