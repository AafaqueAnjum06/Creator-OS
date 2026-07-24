from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.services.pattern_detection_service import PatternDetectionService
from app.services.creator_memory_service import (
    CreatorMemoryService,
    calculate_downstream_confidence,
    KNOWLEDGE_SOURCE_FACTOR,
)
from app.repositories.creator_memory_repository import CreatorMemoryRepository

KNOWLEDGE_TYPE_MEMORY_MAP = {
    "winning_pattern": "successful_strategy",
    "losing_pattern": "failed_strategy",
    "audience_insight": "audience_behavior",
    "content_strategy": "content_pattern",
    "structure_insight": "content_pattern",
}

MEMORY_IMPORTANCE_THRESHOLD = 0.5


def _claim_to_title(claim: str) -> str:
    if len(claim) > 200:
        return claim[:197] + "..."
    return claim[:200]


def _conditions_match(a: dict, b: dict) -> bool:
    return a.get("content_format") == b.get("content_format") and \
           a.get("difficulty_level") == b.get("difficulty_level") and \
           a.get("hook_type") == b.get("hook_type") and \
           a.get("topic") == b.get("topic") and \
           a.get("style") == b.get("style") and \
           a.get("structure_pattern") == b.get("structure_pattern")


class KnowledgeGraphService:

    @staticmethod
    def sync_knowledge(
        db: Session,
        creator_id: int,
    ) -> dict:
        patterns = PatternDetectionService.discover_patterns(db, creator_id)

        created = 0
        updated = 0
        skipped = 0
        memory_links = 0

        for pattern in patterns:
            existing = CreatorKnowledgeRepository.find_matching(
                db,
                creator_id=creator_id,
                knowledge_type=pattern["knowledge_type"],
                conditions=pattern.get("conditions"),
                claim=pattern.get("claim"),
            )

            if existing:
                merged_video_ids = list(set(
                    (existing.supporting_video_ids or []) +
                    pattern.get("supporting_video_ids", [])
                ))
                new_evidence_count = len(merged_video_ids)
                new_confidence = pattern["confidence_score"]
                new_impact = pattern["impact_score"]
                new_validation = (existing.validation_count or 0) + 1

                recalculated_confidence = new_confidence
                if new_confidence >= existing.confidence_score:
                    recalculated_confidence = new_confidence
                else:
                    recalculated_confidence = round(
                        (existing.confidence_score + new_confidence) / 2, 4,
                    )

                CreatorKnowledgeRepository.update(
                    db,
                    existing,
                    claim=pattern["claim"],
                    evidence_count=new_evidence_count,
                    supporting_video_ids=merged_video_ids,
                    impact_score=new_impact,
                    confidence_score=recalculated_confidence,
                    validation_count=new_validation,
                    last_validated_at=datetime.now(timezone.utc).replace(tzinfo=None),
                )
                logger.info(
                    "Knowledge merge: existing_node_id=%d new_evidence_count=%d confidence=%f",
                    existing.id, new_evidence_count, recalculated_confidence,
                )
                updated += 1
            else:
                CreatorKnowledgeRepository.create(
                    db,
                    creator_id=creator_id,
                    knowledge_type=pattern["knowledge_type"],
                    claim=pattern["claim"],
                    conditions=pattern.get("conditions"),
                    evidence_count=pattern["evidence_count"],
                    supporting_video_ids=pattern.get("supporting_video_ids", []),
                    impact_score=pattern["impact_score"],
                    confidence_score=pattern["confidence_score"],
                )
                created += 1

        db.flush()

        memory_links = KnowledgeGraphService._sync_memories(db, creator_id)

        logger.info(
            "KnowledgeGraph: synced creator_id=%d created=%d updated=%d skipped=%d memories=%d",
            creator_id, created, updated, skipped, memory_links,
        )

        return {
            "patterns_discovered": len(patterns),
            "created": created,
            "updated": updated,
            "skipped": skipped,
            "memories_linked": memory_links,
        }

    @staticmethod
    def validate_existing_knowledge(
        db: Session,
        creator_id: int,
    ) -> dict:
        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, creator_id, limit=200)
        intelligence_records = VideoIntelligenceRepository.get_by_user_id(
            db, creator_id, limit=500,
        )
        record_count = len(intelligence_records)

        validated = 0
        confidence_dropped = 0
        confidence_rose = 0

        for node in nodes:
            conditions = node.conditions or {}
            matching_videos = _find_matching_intelligence(conditions, intelligence_records)
            new_video_ids = [r.video_id for r in matching_videos]

            if not new_video_ids:
                continue

            old_count = node.evidence_count
            if new_video_ids and node.supporting_video_ids:
                new_evidence = set(new_video_ids) - set(node.supporting_video_ids or [])
            else:
                new_evidence = set(new_video_ids)

            if not new_evidence:
                continue

            merged = list(set((node.supporting_video_ids or []) + new_video_ids))
            new_count = len(merged)

            from app.services.pattern_detection_service import _get_recency_days
            recency = _get_recency_days(merged, db)

            from app.services.pattern_detection_service import _compute_confidence
            new_confidence = _compute_confidence(
                new_count,
                consistency_ratio=node.confidence_score / max(node.confidence_score, 0.1),
                recency_days=recency,
            )

            CreatorKnowledgeRepository.update(
                db,
                node,
                evidence_count=new_count,
                supporting_video_ids=merged,
                confidence_score=new_confidence,
                validation_count=(node.validation_count or 0) + 1,
                last_validated_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )

            if new_confidence < node.confidence_score:
                confidence_dropped += 1
            elif new_confidence > node.confidence_score:
                confidence_rose += 1
            validated += 1

        db.flush()

        logger.info(
            "KnowledgeGraph: validated creator_id=%d nodes=%d validated=%d rose=%d dropped=%d",
            creator_id, len(nodes), validated, confidence_rose, confidence_dropped,
        )

        return {
            "nodes_checked": len(nodes),
            "validated": validated,
            "confidence_rose": confidence_rose,
            "confidence_dropped": confidence_dropped,
            "total_intelligence_records": record_count,
        }

    @staticmethod
    def _sync_memories(
        db: Session,
        creator_id: int,
    ) -> int:
        knowledge_nodes = CreatorKnowledgeRepository.get_active_knowledge(
            db, creator_id, min_confidence=MEMORY_IMPORTANCE_THRESHOLD,
        )
        existing_memories = CreatorMemoryRepository.get_by_source(
            db, creator_id, "knowledge_graph",
        )

        linked = 0
        for node in knowledge_nodes:
            memory_type = KNOWLEDGE_TYPE_MEMORY_MAP.get(node.knowledge_type)
            if not memory_type:
                continue

            importance = calculate_downstream_confidence(
                node.confidence_score, KNOWLEDGE_SOURCE_FACTOR,
            )
            title = _claim_to_title(node.claim)
            content = _build_memory_content(node)

            existing = _find_existing_memory(existing_memories, node, memory_type)
            if existing:
                CreatorMemoryRepository.update(
                    db, existing,
                    title=title,
                    content=content,
                    importance_score=importance,
                )
            else:
                CreatorMemoryService.create_memory(
                    db,
                    user_id=creator_id,
                    memory_type=memory_type,
                    title=title,
                    content=content,
                    importance_score=importance,
                    source="knowledge_graph",
                )
            linked += 1

        return linked


def _find_matching_intelligence(
    conditions: dict,
    intelligence_records: list,
) -> list:
    if not conditions:
        return []
    matches = []
    for rec in intelligence_records:
        match = True
        for key, value in conditions.items():
            if key == "content_format" and rec.content_format != value:
                match = False
                break
            elif key == "difficulty_level" and rec.difficulty_level != value:
                match = False
                break
            elif key == "hook_type" and rec.hook_type != value:
                match = False
                break
            elif key == "topic" and (rec.topic or "").lower().strip() != value.lower().strip():
                match = False
                break
            elif key == "style" and rec.style != value:
                match = False
                break
            elif key == "structure_pattern" and value:
                stored = ", ".join(sorted(rec.structure_pattern or []))
                if stored != value:
                    match = False
                    break
        if match:
            matches.append(rec)
    return matches


def _build_memory_content(node: CreatorKnowledgeNode) -> str:
    parts = [node.claim]
    if node.conditions:
        cond_str = "; ".join(f"{k}={v}" for k, v in node.conditions.items())
        parts.append(f"Conditions: {cond_str}")
    parts.append(f"Evidence: {node.evidence_count} videos")
    parts.append(f"Confidence: {node.confidence_score:.0%}")
    parts.append(f"Impact: {node.impact_score:.2f}")
    return " | ".join(parts)


def _find_existing_memory(
    existing_memories: list,
    node: CreatorKnowledgeNode,
    memory_type: str,
) -> any:
    claim_start = node.claim[:60].lower()
    for mem in existing_memories:
        if mem.memory_type != memory_type:
            continue
        if mem.title.lower().startswith(claim_start[:30]):
            return mem
        node_cond = node.conditions or {}
        mem_has_conditions = "Conditions:" in (mem.content or "")
        if node_cond and mem_has_conditions:
            for key, val in node_cond.items():
                if f"{key}={val}" in mem.content:
                    return mem
    return None
