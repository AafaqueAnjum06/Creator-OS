from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_memory import CreatorMemory
from app.repositories.creator_memory_repository import CreatorMemoryRepository
from app.repositories.creator_profile_repository import CreatorProfileRepository
from app.services.analytics_engine.feature_extraction import FeatureExtractionService
from app.utils.memory_hash import compute_memory_hash

# Source quality factors for confidence inheritance
KNOWLEDGE_SOURCE_FACTOR = 0.9
PROFILE_SOURCE_FACTOR = 0.8
SUMMARY_SOURCE_FACTOR = 0.8


def calculate_downstream_confidence(
    source_confidence: float,
    factor: float,
) -> float:
    """Ensure downstream confidence never exceeds source confidence."""
    return round(min(source_confidence, source_confidence * factor), 4)


class CreatorMemoryService:

    @staticmethod
    def get_memories(
        db: Session,
        user_id: int,
        memory_type: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        if memory_type:
            memories = CreatorMemoryRepository.get_by_user_and_type(
                db, user_id, memory_type, limit=limit,
            )
        else:
            memories = CreatorMemoryRepository.get_by_user_id(
                db, user_id, limit=limit,
            )
        return [_serialize_memory(m) for m in memories]

    @staticmethod
    def get_important_memories(
        db: Session,
        user_id: int,
        min_importance: float = 0.6,
        limit: int = 20,
    ) -> list[dict]:
        memories = CreatorMemoryRepository.get_important(
            db, user_id, min_importance=min_importance, limit=limit,
        )
        return [_serialize_memory(m) for m in memories]

    @staticmethod
    def create_memory(
        db: Session,
        *,
        user_id: int,
        memory_type: str,
        title: str,
        content: str,
        importance_score: float = 0.5,
        source: str | None = None,
    ) -> dict:
        if memory_type not in CreatorMemory.MEMORY_TYPES:
            raise ValueError(
                f"Invalid memory_type '{memory_type}'. Must be one of: {', '.join(sorted(CreatorMemory.MEMORY_TYPES))}"
            )

        memory_hash = compute_memory_hash(content, memory_type)
        existing = CreatorMemoryRepository.get_by_memory_hash(
            db, user_id, memory_hash,
        )

        if existing:
            logger.info(
                "Memory dedup: existing_id=%d incoming_hash=%s user_id=%d",
                existing.id, memory_hash, user_id,
            )
            merged_importance = max(existing.importance_score, importance_score)
            CreatorMemoryRepository.update(
                db, existing,
                title=title,
                content=content,
                importance_score=merged_importance,
            )
            return _serialize_memory(existing)

        memory = CreatorMemoryRepository.create(
            db,
            user_id=user_id,
            memory_type=memory_type,
            title=title,
            content=content,
            importance_score=importance_score,
            source=source,
            memory_hash=memory_hash,
        )
        logger.info(
            "Created memory id=%d hash=%s type=%s for user_id=%d",
            memory.id, memory_hash, memory_type, user_id,
        )
        return _serialize_memory(memory)

    @staticmethod
    def extract_memories_from_analysis(
        db: Session,
        user_id: int,
    ) -> list[dict]:
        created = []
        features = FeatureExtractionService.extract_features(db, user_id)
        if not features:
            return created

        content_pattern_insight = _build_content_pattern_memory(features)
        if content_pattern_insight:
            mem = CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                source="analysis_pipeline",
                **content_pattern_insight,
            )
            created.append(mem)

        audience_insight = _build_audience_behavior_memory(features)
        if audience_insight:
            mem = CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                source="analysis_pipeline",
                **audience_insight,
            )
            created.append(mem)

        return created

    @staticmethod
    def extract_memories_from_growth(
        db: Session,
        user_id: int,
        growth_result: dict | None = None,
    ) -> list[dict]:
        if not growth_result:
            return []

        created = []
        growth_status = growth_result.get("growth_status", "")
        if growth_status in ("accelerating", "growing"):
            mem = CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                memory_type="successful_strategy",
                title="Growth momentum detected",
                content=(
                    f"Channel is {growth_status}. Current growth strategies "
                    f"appear to be working effectively."
                ),
                importance_score=0.7,
                source="growth_analysis",
            )
            created.append(mem)
        elif growth_status == "declining":
            mem = CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                memory_type="failed_strategy",
                title="Growth decline detected",
                content=(
                    "Channel growth is declining. Previous strategies "
                    "may need revision."
                ),
                importance_score=0.8,
                source="growth_analysis",
            )
            created.append(mem)

        return created

    @staticmethod
    def extract_memories_from_feedback(
        db: Session,
        *,
        user_id: int,
        recommendation_type: str,
        feedback_type: str,
        recommendation_content: str | None = None,
    ) -> dict | None:
        if feedback_type == "applied":
            return CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                memory_type="successful_strategy",
                title="Recommendation applied successfully",
                content=(
                    f"Creator implemented recommendation ({recommendation_type}): "
                    f"{recommendation_content or 'Applied recommendation'}"
                ),
                importance_score=0.7,
                source="feedback_loop",
            )

        if feedback_type == "not_useful":
            return CreatorMemoryService.create_memory(
                db,
                user_id=user_id,
                memory_type="failed_strategy",
                title="Recommendation not useful",
                content=(
                    f"Avoid recommending: {recommendation_content or recommendation_type} "
                    f"(marked as not useful by creator)"
                ),
                importance_score=0.8,
                source="feedback_loop",
            )

        return None

    @staticmethod
    def extract_and_generate_profile(
        db: Session,
        user_id: int,
    ) -> dict | None:
        features = FeatureExtractionService.extract_features(db, user_id)
        if not features:
            return None

        niche = features.get("niche", "N/A")
        content_style = features.get("content_style", "N/A")
        growth_pattern = features.get("growth_pattern", "N/A")
        best_topics = features.get("best_topics", [])
        worst_topics = features.get("worst_topics", [])
        best_upload_days = features.get("best_upload_days", [])
        avg_views = features.get("avg_views", 0)
        avg_video_duration = features.get("avg_video_duration", 0)

        summary = (
            f"Content focuses on {niche} with a {content_style} style. "
            f"Channel is currently {growth_pattern}. "
            f"Average views per video: {avg_views:,}."
        )

        strengths_list = []
        if best_topics:
            strengths_list.append(f"Strong performance in topics: {', '.join(best_topics[:3])}")
        if best_upload_days:
            strengths_list.append(f"Best upload days: {', '.join(best_upload_days[:3])}")
        strengths = "\n".join(strengths_list) if strengths_list else "Growing channel with potential"

        weaknesses_list = []
        if worst_topics:
            weaknesses_list.append(f"Underperforming topics: {', '.join(worst_topics[:3])}")
        if avg_video_duration and avg_video_duration < 300:
            weaknesses_list.append("Short video duration may limit monetization")
        weaknesses = "\n".join(weaknesses_list) if weaknesses_list else "N/A"

        opportunities_list = []
        if growth_pattern in ("declining", "stable"):
            opportunities_list.append("Refresh content strategy to reverse stagnation")
        if best_topics:
            opportunities_list.append(f"Create series around top topic: {best_topics[0]}")
        opportunities_list.append("Increase upload consistency for algorithm favorability")
        opportunities = "\n".join(opportunities_list[:3])

        risks_list = []
        if growth_pattern == "declining":
            risks_list.append("Sustained decline may lead to channel stagnation")
        if not best_topics:
            risks_list.append("No clear content niche identified")
        risks = "\n".join(risks_list) if risks_list else "Low risk profile"

        profile = CreatorProfileRepository.upsert(
            db,
            user_id=user_id,
            summary=summary,
            strengths=strengths,
            weaknesses=weaknesses,
            opportunities=opportunities,
            risks=risks,
        )

        return {
            "summary": profile.summary,
            "strengths": profile.strengths,
            "weaknesses": profile.weaknesses,
            "opportunities": profile.opportunities,
            "risks": profile.risks,
            "generated_at": profile.generated_at,
        }


def _serialize_memory(m: CreatorMemory) -> dict:
    return {
        "id": m.id,
        "user_id": m.user_id,
        "memory_type": m.memory_type,
        "title": m.title,
        "content": m.content,
        "importance_score": m.importance_score,
        "source": m.source,
        "memory_hash": m.memory_hash,
        "created_at": m.created_at,
        "updated_at": m.updated_at,
    }


def _build_content_pattern_memory(features: dict) -> dict | None:
    best_topics = features.get("best_topics", [])
    worst_topics = features.get("worst_topics", [])

    if not best_topics and not worst_topics:
        return None

    parts = []
    if best_topics:
        parts.append(f"Best performing content: {', '.join(best_topics[:3])}")
    if worst_topics:
        parts.append(f"Weakest performing content: {', '.join(worst_topics[:3])}")
    content = ". ".join(parts) + "."

    return {
        "memory_type": "content_pattern",
        "title": "Content performance patterns",
        "content": content,
        "importance_score": 0.7,
    }


def _build_audience_behavior_memory(features: dict) -> dict | None:
    audience = features.get("audience_behavior", {})
    if not audience:
        return None

    content = ", ".join(f"{k}: {v}" for k, v in audience.items())
    return {
        "memory_type": "audience_behavior",
        "title": "Audience behavior insights",
        "content": content if content else "Audience behavior data available",
        "importance_score": 0.6,
    }
