from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_profile_intelligence import CreatorProfileIntelligence
from app.repositories.creator_profile_intelligence_repository import (
    CreatorProfileIntelligenceRepository,
)
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.services.creator_memory_service import (
    CreatorMemoryService,
    calculate_downstream_confidence,
    PROFILE_SOURCE_FACTOR,
)
from app.repositories.creator_memory_repository import CreatorMemoryRepository

MIN_EVIDENCE = 5
TOP_PATTERNS_COUNT = 5
PROFILE_VERSION = "1.0"


def _compute_rank_score(
    confidence: float,
    impact: float,
    evidence_count: int,
    recency_days: float,
) -> float:
    if confidence <= 0 or evidence_count < MIN_EVIDENCE:
        return 0.0

    abs_impact = abs(impact)
    evidence_factor = min(evidence_count / MIN_EVIDENCE, 1.5)
    recency_factor = max(0.5, 1.0 - recency_days / 180.0)

    return round(confidence * abs_impact * evidence_factor * recency_factor, 4)


def _serialize_node(node: CreatorKnowledgeNode) -> dict:
    return {
        "id": node.id,
        "claim": node.claim,
        "conditions": node.conditions or {},
        "evidence_count": node.evidence_count,
        "impact_score": node.impact_score,
        "confidence_score": node.confidence_score,
        "validation_count": node.validation_count or 0,
        "first_detected_at": node.first_detected_at.isoformat() if node.first_detected_at else None,
        "last_validated_at": node.last_validated_at.isoformat() if node.last_validated_at else None,
    }


def _get_recency_days(node: CreatorKnowledgeNode) -> float:
    if node.last_validated_at:
        delta = datetime.now(timezone.utc) - node.last_validated_at.replace(tzinfo=timezone.utc)
        return delta.days
    if node.updated_at:
        delta = datetime.now(timezone.utc) - node.updated_at.replace(tzinfo=timezone.utc)
        return delta.days
    return 180.0


def _aggregate_content_identity(
    winning_nodes: list[tuple[CreatorKnowledgeNode, float]],
    strategy_nodes: list[tuple[CreatorKnowledgeNode, float]],
) -> dict:
    formats = {}
    styles = {}
    topics = set()

    for node, score in winning_nodes + strategy_nodes:
        conds = node.conditions or {}
        fmt = conds.get("content_format")
        if fmt:
            formats[fmt] = formats.get(fmt, 0) + score
        sty = conds.get("style")
        if sty:
            styles[sty] = styles.get(sty, 0) + score
        topic = conds.get("topic")
        if topic:
            topics.add(topic)

    dominant_formats = sorted(formats, key=formats.get, reverse=True)[:3] if formats else []
    dominant_styles = sorted(styles, key=styles.get, reverse=True)[:3] if styles else []

    description_parts = []
    if dominant_formats:
        description_parts.append(f"Dominant format: {dominant_formats[0]}")
    if dominant_styles:
        description_parts.append(f"Style: {dominant_styles[0]}")

    return {
        "description": " | ".join(description_parts) or "Emerging creator identity",
        "dominant_formats": dominant_formats,
        "dominant_styles": dominant_styles,
        "topics": sorted(topics)[:10],
    }


def _aggregate_audience(
    audience_nodes: list[tuple[CreatorKnowledgeNode, float]],
) -> dict:
    difficulties = {}
    audiences = {}
    top_difficulties = []

    for node, score in audience_nodes:
        conds = node.conditions or {}
        diff = conds.get("difficulty_level")
        if diff:
            difficulties[diff] = difficulties.get(diff, 0) + score
        aud = conds.get("target_audience")
        if aud:
            audiences[aud] = audiences.get(aud, 0) + score

    top_difficulties = sorted(difficulties, key=difficulties.get, reverse=True)[:3] if difficulties else []

    return {
        "description": f"Audience insights from {len(audience_nodes)} pattern(s)",
        "top_difficulty_levels": top_difficulties,
        "audience_segments": dict(sorted(audiences.items(), key=lambda x: x[1], reverse=True)[:5]),
        "difficulty_distribution": difficulties,
    }


def _aggregate_winning_patterns(
    winning_nodes: list[tuple[CreatorKnowledgeNode, float]],
) -> list[dict]:
    return [
        {
            "claim": node.claim,
            "conditions": node.conditions or {},
            "evidence_count": node.evidence_count,
            "impact_score": node.impact_score,
            "confidence_score": node.confidence_score,
            "rank_score": score,
        }
        for node, score in winning_nodes[:TOP_PATTERNS_COUNT]
    ]


def _aggregate_losing_patterns(
    losing_nodes: list[tuple[CreatorKnowledgeNode, float]],
) -> list[dict]:
    return [
        {
            "claim": node.claim,
            "conditions": node.conditions or {},
            "evidence_count": node.evidence_count,
            "impact_score": node.impact_score,
            "confidence_score": node.confidence_score,
            "rank_score": score,
        }
        for node, score in losing_nodes[:TOP_PATTERNS_COUNT]
    ]


def _build_strengths(winning_patterns: list[dict]) -> list[str]:
    return [p["claim"] for p in winning_patterns[:3]]


def _build_weaknesses(losing_patterns: list[dict]) -> list[str]:
    return [p["claim"] for p in losing_patterns[:3]]


def _build_strategy_summary(
    winning_patterns: list[dict],
    content_identity: dict,
    audience: dict,
    confidence: float,
) -> dict:
    parts = []
    if winning_patterns:
        top = winning_patterns[0]
        parts.append(top["claim"])
    if content_identity.get("dominant_formats"):
        parts.append(f"Focus: {content_identity['dominant_formats'][0]}")
    if audience.get("top_difficulty_levels"):
        parts.append(f"Audience: {audience['top_difficulty_levels'][0]} level")

    return {
        "description": ". ".join(parts) if parts else "Creator profile building",
        "confidence": confidence,
        "pattern_count": len(winning_patterns),
    }


def _compute_overall_confidence(
    ranked: list[tuple[CreatorKnowledgeNode, float]],
) -> float:
    if not ranked:
        return 0.0
    weighted_sum = sum(
        node.confidence_score * score
        for node, score in ranked
        if score > 0
    )
    total_weight = sum(score for _, score in ranked if score > 0)
    if total_weight <= 0:
        return 0.0
    return round(min(1.0, weighted_sum / total_weight), 4)


class CreatorProfileIntelligenceService:

    @staticmethod
    def generate_profile(
        db: Session,
        creator_id: int,
    ) -> dict:
        nodes = CreatorKnowledgeRepository.get_by_creator_id(
            db, creator_id, limit=200,
        )

        if not nodes:
            logger.info(
                "ProfileIntelligence: no knowledge nodes for creator_id=%d",
                creator_id,
            )
            return {"updated": False, "reason": "no_knowledge"}

        ranked = []
        for node in nodes:
            recency_days = _get_recency_days(node)
            score = _compute_rank_score(
                node.confidence_score,
                node.impact_score,
                node.evidence_count,
                recency_days,
            )
            if score > 0:
                ranked.append((node, score))

        ranked.sort(key=lambda x: x[1], reverse=True)

        if not ranked:
            logger.info(
                "ProfileIntelligence: no ranked nodes for creator_id=%d",
                creator_id,
            )
            return {"updated": False, "reason": "no_ranked_nodes"}

        winning_nodes = [
            (n, s) for n, s in ranked
            if n.knowledge_type == "winning_pattern"
        ]
        losing_nodes = [
            (n, s) for n, s in ranked
            if n.knowledge_type == "losing_pattern"
        ]
        audience_nodes = [
            (n, s) for n, s in ranked
            if n.knowledge_type == "audience_insight"
        ]
        strategy_nodes = [
            (n, s) for n, s in ranked
            if n.knowledge_type == "content_strategy"
        ]
        structure_nodes = [
            (n, s) for n, s in ranked
            if n.knowledge_type == "structure_insight"
        ]

        winning_patterns = _aggregate_winning_patterns(winning_nodes)
        losing_patterns = _aggregate_losing_patterns(losing_nodes)
        audience = _aggregate_audience(audience_nodes)
        content_identity = _aggregate_content_identity(winning_nodes, strategy_nodes)
        strengths = _build_strengths(winning_patterns)
        weaknesses = _build_weaknesses(losing_patterns)
        overall_confidence = _compute_overall_confidence(ranked)
        strategy_summary = _build_strategy_summary(
            winning_patterns, content_identity, audience, overall_confidence,
        )

        profile_data = {
            "audience": audience,
            "content_identity": content_identity,
            "winning_patterns": winning_patterns,
            "losing_patterns": losing_patterns,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "strategy_summary": strategy_summary,
            "knowledge_summary": {
                "total_nodes": len(nodes),
                "ranked_nodes": len(ranked),
                "winning_count": len(winning_nodes),
                "losing_count": len(losing_nodes),
                "audience_insights": len(audience_nodes),
                "strategy_insights": len(strategy_nodes),
                "structure_insights": len(structure_nodes),
            },
            "version": PROFILE_VERSION,
            "generated_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        }

        existing = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, creator_id,
        )
        old_profile = existing.profile_data if existing else None

        CreatorProfileIntelligenceRepository.upsert(
            db,
            creator_id=creator_id,
            profile_data=profile_data,
            confidence_score=overall_confidence,
            knowledge_count=len(ranked),
        )

        changes = _compute_changes(old_profile, profile_data) if old_profile else {
            "new_profile": True,
            "previous": None,
        }

        logger.info(
            "ProfileIntelligence: generated for creator_id=%d confidence=%f nodes=%d ranked=%d",
            creator_id, overall_confidence, len(nodes), len(ranked),
        )

        memory_linked = CreatorProfileIntelligenceService._sync_memory(
            db, creator_id, profile_data, overall_confidence,
        )

        return {
            "updated": True,
            "confidence_score": overall_confidence,
            "knowledge_count": len(ranked),
            "profile_data": profile_data,
            "changes": changes,
            "memory_linked": memory_linked,
        }

    @staticmethod
    def get_profile(
        db: Session,
        creator_id: int,
    ) -> dict | None:
        profile = CreatorProfileIntelligenceRepository.get_by_creator_id(
            db, creator_id,
        )
        if not profile:
            return None
        return {
            "id": profile.id,
            "creator_id": profile.creator_id,
            "profile_data": profile.profile_data,
            "confidence_score": profile.confidence_score,
            "knowledge_count": profile.knowledge_count,
            "last_updated_at": profile.last_updated_at,
            "created_at": profile.created_at,
            "updated_at": profile.updated_at,
        }


    @staticmethod
    def _sync_memory(
        db: Session,
        creator_id: int,
        profile_data: dict,
        confidence: float,
    ) -> bool:
        if confidence < 0.5:
            return False

        audience = profile_data.get("audience", {})
        identity = profile_data.get("content_identity", {})
        strategy = profile_data.get("strategy_summary", {})

        description = strategy.get("description", "Creator intelligence profile generated")
        title_parts = []
        if identity.get("dominant_formats"):
            title_parts.append(f"{identity['dominant_formats'][0].capitalize()} creator")
        if audience.get("top_difficulty_levels"):
            title_parts.append(f"targeting {audience['top_difficulty_levels'][0]} audience")
        title = " | ".join(title_parts) if title_parts else "Creator intelligence profile"

        content_parts = [description]
        if identity.get("dominant_formats"):
            content_parts.append(f"Formats: {', '.join(identity['dominant_formats'][:3])}")
        if identity.get("dominant_styles"):
            content_parts.append(f"Styles: {', '.join(identity['dominant_styles'][:3])}")
        if audience.get("top_difficulty_levels"):
            content_parts.append(f"Difficulty: {', '.join(audience['top_difficulty_levels'][:3])}")
        if profile_data.get("winning_patterns"):
            content_parts.append(f"Top pattern: {profile_data['winning_patterns'][0].get('claim', 'N/A')}")
        content_parts.append(f"Confidence: {confidence:.0%}")

        existing_memories = CreatorMemoryRepository.get_by_source(
            db, creator_id, "profile_intelligence",
        )
        memory_importance = calculate_downstream_confidence(
            confidence, PROFILE_SOURCE_FACTOR,
        )

        if existing_memories:
            mem = existing_memories[0]
            CreatorMemoryRepository.update(
                db, mem,
                title=title[:255],
                content=" | ".join(content_parts),
                importance_score=memory_importance,
            )
        else:
            CreatorMemoryService.create_memory(
                db,
                user_id=creator_id,
                memory_type="ai_observation",
                title=title[:255],
                content=" | ".join(content_parts),
                importance_score=memory_importance,
                source="profile_intelligence",
            )
        return True


def _compute_changes(old: dict, new: dict) -> dict:
    if not old:
        return {"new_profile": True, "previous": None}

    changes = {}

    old_audience = old.get("audience", {})
    new_audience = new.get("audience", {})
    if old_audience.get("top_difficulty_levels") != new_audience.get("top_difficulty_levels"):
        changes["audience"] = {
            "from": old_audience.get("top_difficulty_levels"),
            "to": new_audience.get("top_difficulty_levels"),
        }

    old_identity = old.get("content_identity", {})
    new_identity = new.get("content_identity", {})
    if old_identity.get("dominant_formats") != new_identity.get("dominant_formats"):
        changes["content_identity"] = {
            "from": old_identity.get("dominant_formats", [])[:1],
            "to": new_identity.get("dominant_formats", [])[:1],
        }

    old_strengths = set(old.get("strengths", []))
    new_strengths = set(new.get("strengths", []))
    gained = new_strengths - old_strengths
    lost = old_strengths - new_strengths
    if gained or lost:
        changes["strengths"] = {"gained": list(gained), "lost": list(lost)}

    old_weaknesses = set(old.get("weaknesses", []))
    new_weaknesses = set(new.get("weaknesses", []))
    gained = new_weaknesses - old_weaknesses
    lost = old_weaknesses - new_weaknesses
    if gained or lost:
        changes["weaknesses"] = {"gained": list(gained), "lost": list(lost)}

    return changes
