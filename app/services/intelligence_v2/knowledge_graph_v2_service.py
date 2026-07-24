import statistics
from collections import defaultdict
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.knowledge_graph_edge import KnowledgeGraphEdge
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.intelligence_v2.knowledge_graph_edge_repository import KnowledgeGraphEdgeRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.services.pattern_detection_service import PatternDetectionService

GRAPH_VERSION = "2.0"

ENTITY_TYPES = frozenset({
    "creator", "video", "topic", "series", "experiment",
    "audience", "trend", "hook", "thumbnail", "format",
    "competitor", "prediction", "risk", "opportunity",
    "memory", "recommendation", "decision",
})

RELATIONSHIP_TYPES = frozenset({
    "covers", "belongs_to", "targets", "performs_well_with",
    "underperforms_with", "led_to", "follows", "competes_with",
    "predicts", "mitigates", "creates_opportunity", "creates_risk",
    "evidences", "contradicts", "evolves_into", "precedes",
    "similar_to", "improves", "reduces", "correlates_with",
    "relates", "chain",
})

MAX_TRAVERSAL_DEPTH = 5


class KnowledgeGraphV2Service:

    @staticmethod
    def build_and_sync(db: Session, creator_id: int, pipeline_execution_id: int | None = None) -> dict:
        patterns = PatternDetectionService.discover_patterns(db, creator_id)
        limit_intel = 500
        intel_count = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == creator_id).count()
        if intel_count > limit_intel:
            logger.warning(
                "KnowledgeGraphV2: creator_id=%d has %d intelligence rows, truncating to %d",
                creator_id, intel_count, limit_intel,
            )
        intelligence = VideoIntelligenceRepository.get_by_user_id(db, creator_id, limit=limit_intel)

        limit_transcript = 500
        transcript_count = db.query(VideoTranscriptIntelligence).filter(
            VideoTranscriptIntelligence.user_id == creator_id,
        ).count()
        if transcript_count > limit_transcript:
            logger.warning(
                "KnowledgeGraphV2: creator_id=%d has %d transcript rows, truncating to %d",
                creator_id, transcript_count, limit_transcript,
            )
        transcript = (
            db.query(VideoTranscriptIntelligence)
            .filter(VideoTranscriptIntelligence.user_id == creator_id)
            .limit(limit_transcript)
            .all()
        )

        limit_nodes = 500
        node_count = db.query(CreatorKnowledgeNode).filter(CreatorKnowledgeNode.creator_id == creator_id).count()
        if node_count > limit_nodes:
            logger.warning(
                "KnowledgeGraphV2: creator_id=%d has %d knowledge nodes, truncating to %d",
                creator_id, node_count, limit_nodes,
            )
        existing_nodes = CreatorKnowledgeRepository.get_by_creator_id(db, creator_id, limit=limit_nodes)
        node_map = {n.id: n for n in existing_nodes}

        stats = {"nodes_created": 0, "nodes_updated": 0, "relationships_inferred": 0, "edges_created": 0}

        for pattern in patterns:
            existing = CreatorKnowledgeRepository.find_matching(
                db, creator_id=creator_id,
                knowledge_type=pattern["knowledge_type"],
                conditions=pattern.get("conditions"),
                claim=pattern.get("claim"),
            )
            if existing:
                merged_video_ids = list(set((existing.supporting_video_ids or []) + pattern.get("supporting_video_ids", [])))
                recalculated_confidence = max(existing.confidence_score, pattern["confidence_score"])
                if pattern["confidence_score"] < existing.confidence_score:
                    recalculated_confidence = round((existing.confidence_score + pattern["confidence_score"]) / 2, 4)
                CreatorKnowledgeRepository.update(
                    db, existing,
                    claim=pattern["claim"],
                    evidence_count=len(merged_video_ids),
                    supporting_video_ids=merged_video_ids,
                    impact_score=pattern["impact_score"],
                    confidence_score=recalculated_confidence,
                    validation_count=(existing.validation_count or 0) + 1,
                    last_validated_at=datetime.now(timezone.utc),
                )
                stats["nodes_updated"] += 1
            else:
                CreatorKnowledgeRepository.create(
                    db, creator_id=creator_id,
                    knowledge_type=pattern["knowledge_type"],
                    claim=pattern["claim"],
                    conditions=pattern.get("conditions"),
                    evidence_count=pattern["evidence_count"],
                    supporting_video_ids=pattern.get("supporting_video_ids", []),
                    impact_score=pattern["impact_score"],
                    confidence_score=pattern["confidence_score"],
                )
                stats["nodes_created"] += 1

        topics = KnowledgeGraphV2Service._extract_topics(intelligence)
        relationships = KnowledgeGraphV2Service._infer_relationships(db, creator_id, intelligence, transcript, topics)

        stats["relationships_inferred"] = len(relationships)

        KnowledgeGraphV2Service._persist_edges(
            db=db,
            creator_id=creator_id,
            relationships=relationships,
            pipeline_execution_id=pipeline_execution_id,
        )
        stats["edges_created"] = len(relationships)

        logger.info(
            "KnowledgeGraphV2: creator_id=%d created=%d updated=%d relationships=%d edges=%d",
            creator_id, stats["nodes_created"], stats["nodes_updated"], stats["relationships_inferred"], stats["edges_created"],
        )
        return stats

    @staticmethod
    def _extract_topics(intelligence: list) -> dict:
        topic_data = defaultdict(lambda: {"count": 0, "video_ids": [], "avg_views": 0, "total_views": 0})
        for ti in intelligence:
            if ti.topic:
                t = ti.topic.lower().strip()
                topic_data[t]["count"] += 1
                topic_data[t]["video_ids"].append(ti.video_id)
        return dict(topic_data)

    @staticmethod
    def _infer_relationships(db: Session, creator_id: int, intelligence: list, transcript: list, topics: dict) -> list[dict]:
        relationships = []

        video_ids = [ti.video_id for ti in intelligence]
        analytics_rows = (
            db.query(VideoAnalytics)
            .filter(VideoAnalytics.video_id.in_(video_ids))
            .all()
        )
        view_data = {a.video_id: a.views or 0 for a in analytics_rows}

        for topic, data in topics.items():
            if data["count"] >= 2:
                topic_views = [view_data.get(vid, 0) for vid in data["video_ids"]]
                avg_views = statistics.mean(topic_views) if topic_views else 0
                relationships.append({
                    "source_type": "topic",
                    "source_id": topic,
                    "target_type": "video",
                    "target_ids": data["video_ids"],
                    "relationship_type": "covers",
                    "strength": min(data["count"] / 10, 1.0),
                    "confidence": min(0.5 + data["count"] * 0.1, 0.95),
                    "metadata": {"count": data["count"], "avg_views": int(avg_views)},
                })

        format_topic_map = defaultdict(lambda: defaultdict(list))
        for ti in intelligence:
            if ti.content_format and ti.topic:
                format_topic_map[ti.content_format][ti.topic.lower().strip()].append(ti.video_id)
        for fmt, topics_dict in format_topic_map.items():
            for topic, vids in topics_dict.items():
                if len(vids) >= 2:
                    relationships.append({
                        "source_type": "format",
                        "source_id": fmt,
                        "target_type": "topic",
                        "target_ids": [topic],
                        "relationship_type": "performs_well_with",
                        "strength": min(len(vids) / 5, 1.0),
                        "confidence": min(0.4 + len(vids) * 0.1, 0.9),
                        "metadata": {"video_count": len(vids)},
                    })

        hook_format_map = defaultdict(lambda: defaultdict(list))
        for ti in intelligence:
            if ti.hook_type and ti.content_format:
                hook_format_map[ti.hook_type][ti.content_format].append(ti.video_id)
        for hook, formats_dict in hook_format_map.items():
            for fmt, vids in formats_dict.items():
                if len(vids) >= 2:
                    relationships.append({
                        "source_type": "hook",
                        "source_id": hook,
                        "target_type": "format",
                        "target_ids": [fmt],
                        "relationship_type": "improves",
                        "strength": min(len(vids) / 5, 1.0),
                        "confidence": min(0.4 + len(vids) * 0.1, 0.9),
                        "metadata": {"video_count": len(vids)},
                    })

        return relationships

    @staticmethod
    def _acquire_creator_lock(db: Session, creator_id: int) -> None:
        if db.bind.dialect.name == "postgresql":
            db.execute(
                sa.text("SELECT pg_advisory_xact_lock(:key)"),
                {"key": creator_id},
            )

    @staticmethod
    def _persist_edges(
        db: Session,
        creator_id: int,
        relationships: list[dict],
        pipeline_execution_id: int | None = None,
    ) -> int:
        KnowledgeGraphV2Service._acquire_creator_lock(db, creator_id)
        flat_edges = []
        for rel in relationships:
            rel_entry = dict(rel)
            raw_source_type = rel_entry.get("source_type", "")
            raw_target_type = rel_entry.get("target_type", "")
            raw_rel_type = rel_entry.get("relationship_type", "")
            if raw_source_type not in ENTITY_TYPES:
                raise ValueError(f"Invalid source_type '{raw_source_type}'. Must be one of: {sorted(ENTITY_TYPES)}")
            if raw_target_type not in ENTITY_TYPES:
                raise ValueError(f"Invalid target_type '{raw_target_type}'. Must be one of: {sorted(ENTITY_TYPES)}")
            if raw_rel_type not in RELATIONSHIP_TYPES:
                raise ValueError(f"Invalid relationship_type '{raw_rel_type}'. Must be one of: {sorted(RELATIONSHIP_TYPES)}")
            target_ids = rel_entry.pop("target_ids", [])
            source_node_id = rel_entry.pop("source_node_id", None)
            for target_id in target_ids:
                edge = dict(rel_entry)
                edge["target_id"] = target_id
                edge["source_node_id"] = source_node_id
                flat_edges.append(edge)
        if not flat_edges:
            return 0

        try:
            with db.begin_nested():
                KnowledgeGraphEdgeRepository.delete_by_creator_id(db, creator_id)
                KnowledgeGraphEdgeRepository.bulk_create(
                    db=db,
                    creator_id=creator_id,
                    edges=flat_edges,
                    pipeline_execution_id=pipeline_execution_id,
                )
        except Exception:
            logger.exception(
                "KnowledgeGraphV2: atomic edge rebuild failed for creator_id=%d, rolling back",
                creator_id,
            )
            raise

        return len(flat_edges)

    @staticmethod
    def traverse_graph(
        db: Session,
        creator_id: int,
        entity_type: str,
        entity_id: str,
        max_depth: int = 2,
        edge_limit: int = 50,
        max_nodes: int = 500,
    ) -> list[dict]:
        if entity_type not in ENTITY_TYPES:
            raise ValueError(f"Invalid entity_type '{entity_type}'. Must be one of: {sorted(ENTITY_TYPES)}")
        logger.info(
            "GraphTraversal: creator_id=%d type=%s id=%s depth=%d edge_limit=%d max_nodes=%d",
            creator_id, entity_type, entity_id, max_depth, edge_limit, max_nodes,
        )
        if max_depth < 1:
            return []
        depth = min(max_depth, MAX_TRAVERSAL_DEPTH)
        if depth < max_depth:
            logger.warning(
                "GraphTraversal: creator_id=%d max_depth=%d clamped to %d",
                creator_id, max_depth, depth,
            )
        safe_edge_limit = max(1, min(edge_limit, 500))
        safe_max_nodes = max(1, min(max_nodes, 5000))
        visited = set()
        path: list[str] = []
        results: list[dict] = []
        _max_nodes_warned = False

        def _dfs(current_type: str, current_id: str, remaining: int) -> None:
            nonlocal _max_nodes_warned
            key = f"{current_type}:{current_id}"
            if key in visited:
                return
            if len(results) >= safe_max_nodes:
                if not _max_nodes_warned:
                    logger.warning(
                        "GraphTraversal: hit max_nodes=%d limit for creator_id=%d",
                        safe_max_nodes, creator_id,
                    )
                    _max_nodes_warned = True
                return
            visited.add(key)
            if remaining < depth:
                path.append(key)
                results.append({
                    "entity_type": current_type,
                    "entity_id": current_id,
                    "path": list(path),
                    "depth": depth - remaining,
                })
            if remaining == 0:
                if remaining < depth:
                    path.pop()
                return
            edges = KnowledgeGraphEdgeRepository.get_outgoing_edges(
                db, creator_id, current_type, current_id, limit=safe_edge_limit,
            )
            if len(edges) == safe_edge_limit:
                logger.warning(
                    "GraphTraversal: hit edge_limit=%d for %s:%s, may miss edges",
                    safe_edge_limit, current_type, current_id,
                )
            for edge in edges:
                _dfs(edge.target_type, edge.target_id, remaining - 1)
            if remaining < depth:
                path.pop()

        _dfs(entity_type, entity_id, depth)
        return results

    @staticmethod
    def find_similar_entities(db: Session, creator_id: int, entity_type: str, entity_id: str, limit: int = 10) -> list[dict]:
        logger.info("SimilarSearch: creator_id=%d type=%s id=%s", creator_id, entity_type, entity_id)
        target_claims = set()
        query_nodes = db.query(CreatorKnowledgeNode).filter(
            CreatorKnowledgeNode.creator_id == creator_id,
            CreatorKnowledgeNode.knowledge_type == entity_type,
        ).all()
        target_normalized = entity_id.lower().strip()
        for node in query_nodes:
            if node.claim and node.claim.lower().strip() == target_normalized:
                target_claims = set(node.claim.lower().split())
                break
            if node.conditions and isinstance(node.conditions, dict):
                for val in node.conditions.values():
                    if str(val).lower().strip() == target_normalized:
                        target_claims = set(node.claim.lower().split())
                        break
        if not target_claims:
            return []

        scored = []
        for node in query_nodes:
            if not node.claim:
                continue
            node_lower = node.claim.lower()
            if node_lower.strip() == target_normalized:
                continue
            node_words = set(node_lower.split())
            if not node_words:
                continue
            intersection = len(target_claims & node_words)
            union = len(target_claims | node_words)
            jaccard = intersection / union if union > 0 else 0.0
            if jaccard > 0:
                scored.append({
                    "entity_type": entity_type,
                    "entity_id": node.claim,
                    "node_id": node.id,
                    "knowledge_type": node.knowledge_type,
                    "similarity_score": round(jaccard, 4),
                    "confidence": node.confidence_score,
                })

        scored.sort(key=lambda x: (-x["similarity_score"], -x["confidence"]))
        return scored[:limit]

    @staticmethod
    def reason_over_graph(db: Session, creator_id: int, query: str) -> list[dict]:
        logger.info("GraphReasoning: creator_id=%d query=%s", creator_id, query)
        query_lower = query.lower().strip()
        tokens = {t for t in query_lower.split() if len(t) > 2}

        source_types = KnowledgeGraphEdgeRepository.get_distinct_source_types(db, creator_id)
        matched_types = {st for st in source_types if st.lower() in query_lower}
        relationship_types = KnowledgeGraphEdgeRepository.get_distinct_relationship_types(db, creator_id)
        matched_rels = {rt for rt in relationship_types if any(t in rt.lower() for t in tokens)}

        edge_limit = 500
        total = db.query(KnowledgeGraphEdge).filter(
            KnowledgeGraphEdge.creator_id == creator_id,
        ).count()
        if total > edge_limit:
            logger.warning(
                "GraphReasoning: creator_id=%d has %d edges, truncating to %d",
                creator_id, total, edge_limit,
            )
        all_edges = KnowledgeGraphEdgeRepository.get_all_edges_for_creator(db, creator_id, limit=edge_limit)
        results = []
        for e in all_edges:
            if matched_types and e.source_type not in matched_types:
                continue
            if matched_rels and e.relationship_type not in matched_rels:
                continue
            if not matched_types and not matched_rels:
                continue
            entry = {
                "source_type": e.source_type,
                "source_id": e.source_id,
                "target_type": e.target_type,
                "target_id": e.target_id,
                "relationship_type": e.relationship_type,
                "strength": e.strength,
                "confidence": e.confidence,
            }
            if e.metadata_json:
                entry["metadata"] = e.metadata_json
            results.append(entry)

        logger.info("GraphReasoning: creator_id=%d matched=%d results=%d", creator_id, len(matched_types) + len(matched_rels), len(results))
        return results
