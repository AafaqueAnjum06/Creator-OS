from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_experiment import CreatorExperiment
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_recommendation import CreatorRecommendation
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_recommendation_repository import (
    CreatorRecommendationRepository,
)
from app.services.creator_experiment_service import CreatorExperimentService

MIN_KNOWLEDGE_CONFIDENCE = 0.4
MAX_RECOMMENDATIONS_PER_CYCLE = 10
EXPIRATION_DAYS = 30

_TYPE_PRIORITY_MAP: dict[str, float] = {
    "winning_pattern": 1.0,
    "content_strategy": 0.9,
    "audience_insight": 0.8,
    "structure_insight": 0.7,
    "losing_pattern": 0.3,
}

_TYPE_TO_RECOMMENDATION_MAP: dict[str, str] = {
    "winning_pattern": "winning_pattern",
    "content_strategy": "content_strategy",
    "audience_insight": "audience_insight",
    "structure_insight": "structure_insight",
    "losing_pattern": "content_strategy",
}

_HIGH_IMPACT_THRESHOLD = 0.7


def _compute_knowledge_score(node: CreatorKnowledgeNode) -> float:
    confidence = min(max(node.confidence_score, 0.0), 1.0)
    impact = min(max(node.impact_score, 0.0), 1.0)
    evidence = min((node.evidence_count or 0) / 10.0, 1.0)

    if node.last_validated_at:
        days_since = (datetime.now(timezone.utc).replace(tzinfo=None) - node.last_validated_at).days
        recency = max(0.0, 1.0 - days_since / 180.0)
    else:
        recency = 0.5

    validation = min((node.validation_count or 0) / 5.0, 1.0)

    type_weight = _TYPE_PRIORITY_MAP.get(node.knowledge_type, 0.5)

    score = (
        confidence * 0.30
        + impact * 0.25
        + evidence * 0.15
        + recency * 0.10
        + validation * 0.10
        + type_weight * 0.10
    )

    return round(min(max(score, 0.0), 1.0), 4)


def _build_recommendation_title(node: CreatorKnowledgeNode) -> str:
    prefix = "Avoid: " if node.knowledge_type == "losing_pattern" else ""
    claim = node.claim
    if len(claim) > 200:
        claim = claim[:197] + "..."
    return f"{prefix}{claim}"


def _build_recommendation_description(node: CreatorKnowledgeNode) -> str:
    parts = [node.claim]
    if node.conditions:
        cond_str = "; ".join(f"{k}={v}" for k, v in node.conditions.items())
        parts.append(f"Context: {cond_str}")
    parts.append(f"Evidence: {node.evidence_count} videos")
    parts.append(f"Confidence: {node.confidence_score:.0%}")
    return " | ".join(parts)


def _build_reasoning(node: CreatorKnowledgeNode) -> str:
    lines = [
        f"Based on knowledge type '{node.knowledge_type}'",
        f"Confidence: {node.confidence_score:.0%}",
        f"Impact score: {node.impact_score:.2f}",
        f"Supporting evidence: {node.evidence_count} videos",
    ]
    if node.conditions:
        lines.append(f"Conditions: {node.conditions}")
    return "\n".join(lines)


def _build_expected_outcome(node: CreatorKnowledgeNode) -> dict:
    outcome: dict[str, Any] = {}
    if node.conditions:
        outcome["conditions"] = node.conditions
    if node.impact_score >= _HIGH_IMPACT_THRESHOLD:
        outcome["views_comparison"] = "higher"
        outcome["impact_level"] = "high"
        outcome["estimated_improvement"] = f"{node.impact_score:.0%}"
    else:
        outcome["views_comparison"] = "higher"
        outcome["impact_level"] = "moderate"
    return outcome


class CreatorRecommendationService:

    @staticmethod
    def generate_for_creator(
        db: Session,
        creator_id: int,
    ) -> list[CreatorRecommendation]:
        nodes = CreatorKnowledgeRepository.get_active_knowledge(
            db, creator_id, min_confidence=MIN_KNOWLEDGE_CONFIDENCE, limit=200,
        )

        if not nodes:
            logger.info(
                "No active knowledge nodes for creator_id=%d, skipping recommendation generation",
                creator_id,
            )
            return []

        scored = []
        for node in nodes:
            score = _compute_knowledge_score(node)
            scored.append((score, node))

        scored.sort(key=lambda x: x[0], reverse=True)

        top_nodes = scored[:MAX_RECOMMENDATIONS_PER_CYCLE]

        created = []
        for score, node in top_nodes:
            existing_recommendations = (
                db.query(CreatorRecommendation)
                .filter(
                    CreatorRecommendation.creator_id == creator_id,
                    CreatorRecommendation.status.in_(["generated", "accepted"]),
                )
                .count()
            )
            if existing_recommendations >= MAX_RECOMMENDATIONS_PER_CYCLE * 2:
                logger.info(
                    "Too many active recommendations for creator_id=%d, stopping generation",
                    creator_id,
                )
                break

            recommendation_type = _TYPE_TO_RECOMMENDATION_MAP.get(
                node.knowledge_type, "content_strategy",
            )

            rec = CreatorRecommendationRepository.create(
                db,
                creator_id=creator_id,
                recommendation_type=recommendation_type,
                title=_build_recommendation_title(node),
                source_knowledge_ids=[node.id],
                description=_build_recommendation_description(node),
                reasoning=_build_reasoning(node),
                expected_outcome=_build_expected_outcome(node),
                confidence_score=score,
            )
            created.append(rec)

        if created:
            logger.info(
                "Generated %d recommendations for creator_id=%d",
                len(created), creator_id,
            )

        return created

    @staticmethod
    def accept_recommendation(
        db: Session,
        recommendation_id: int,
    ) -> dict:
        rec = CreatorRecommendationRepository.get_by_id(db, recommendation_id)
        if not rec:
            raise ValueError(f"Recommendation not found: id={recommendation_id}")

        if rec.status != "generated":
            raise ValueError(
                f"Recommendation id={recommendation_id} has status '{rec.status}', "
                f"must be 'generated' to accept"
            )

        source_knowledge_ids = rec.source_knowledge_ids or []
        knowledge_nodes = []
        for kid in source_knowledge_ids:
            node = CreatorKnowledgeRepository.get_by_id(db, kid)
            if node:
                knowledge_nodes.append(node)

        experiment_type = _recommendation_type_to_experiment_type(rec.recommendation_type)
        hypothesis = rec.title
        if len(hypothesis) > 500:
            hypothesis = hypothesis[:497] + "..."

        experiment = CreatorExperimentService.create_experiment(
            db,
            creator_id=rec.creator_id,
            experiment_type=experiment_type,
            hypothesis=hypothesis,
            expected_outcome=rec.expected_outcome,
        )

        CreatorRecommendationRepository.update(
            db,
            rec,
            status="accepted",
            experiment_id=experiment.id,
        )

        logger.info(
            "Recommendation id=%d accepted, experiment id=%d created for creator_id=%d",
            recommendation_id, experiment.id, rec.creator_id,
        )

        return {
            "recommendation_id": rec.id,
            "status": "accepted",
            "experiment_id": experiment.id,
        }

    @staticmethod
    def reject_recommendation(
        db: Session,
        recommendation_id: int,
    ) -> dict:
        rec = CreatorRecommendationRepository.get_by_id(db, recommendation_id)
        if not rec:
            raise ValueError(f"Recommendation not found: id={recommendation_id}")

        if rec.status != "generated":
            raise ValueError(
                f"Recommendation id={recommendation_id} has status '{rec.status}', "
                f"must be 'generated' to reject"
            )

        CreatorRecommendationRepository.update(
            db,
            rec,
            status="rejected",
        )

        logger.info(
            "Recommendation id=%d rejected for creator_id=%d",
            recommendation_id, rec.creator_id,
        )

        return {
            "recommendation_id": rec.id,
            "status": "rejected",
        }

    @staticmethod
    def complete_recommendation(
        db: Session,
        recommendation_id: int,
    ) -> dict:
        rec = CreatorRecommendationRepository.get_by_id(db, recommendation_id)
        if not rec:
            raise ValueError(f"Recommendation not found: id={recommendation_id}")

        if rec.status != "accepted":
            raise ValueError(
                f"Recommendation id={recommendation_id} has status '{rec.status}', "
                f"must be 'accepted' to complete"
            )

        CreatorRecommendationRepository.update(
            db,
            rec,
            status="completed",
        )

        logger.info(
            "Recommendation id=%d completed for creator_id=%d",
            recommendation_id, rec.creator_id,
        )

        return {
            "recommendation_id": rec.id,
            "status": "completed",
        }

    @staticmethod
    def expire_old_recommendations(
        db: Session,
        creator_id: int,
        days: int = EXPIRATION_DAYS,
    ) -> int:
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None)
        from datetime import timedelta
        cutoff = cutoff - timedelta(days=days)

        old_recommendations = (
            db.query(CreatorRecommendation)
            .filter(
                CreatorRecommendation.creator_id == creator_id,
                CreatorRecommendation.status == "generated",
                CreatorRecommendation.created_at < cutoff,
            )
            .all()
        )

        expired_count = 0
        for rec in old_recommendations:
            CreatorRecommendationRepository.update(
                db,
                rec,
                status="expired",
            )
            expired_count += 1

        if expired_count:
            logger.info(
                "Expired %d old recommendations for creator_id=%d",
                expired_count, creator_id,
            )

        return expired_count

    @staticmethod
    def evaluate_recommendation_feedback(
        db: Session,
        experiment_id: int,
    ) -> dict:
        rec = CreatorRecommendationRepository.get_by_experiment_id(db, experiment_id)
        if not rec:
            return {
                "recommendation_id": None,
                "status": "no_recommendation",
                "message": "No recommendation linked to this experiment",
            }

        experiment = (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.id == experiment_id)
            .first()
        )
        if not experiment:
            raise ValueError(f"Experiment not found: id={experiment_id}")

        validation = experiment.validation

        if validation == "validated" or validation == "partially_validated":
            result = CreatorRecommendationService.complete_recommendation(db, rec.id)
            logger.info(
                "Recommendation id=%d completed via experiment id=%d validation=%s",
                rec.id, experiment_id, validation,
            )
            return {
                "recommendation_id": rec.id,
                "status": "completed",
                "validation": validation,
            }
        elif validation == "failed":
            CreatorRecommendationRepository.update(
                db,
                rec,
                status="completed",
            )
            logger.info(
                "Recommendation id=%d marked completed (experiment failed) for experiment id=%d",
                rec.id, experiment_id,
            )
            return {
                "recommendation_id": rec.id,
                "status": "completed",
                "validation": "failed",
            }

        return {
            "recommendation_id": rec.id,
            "status": "unchanged",
            "validation": validation,
        }

    @staticmethod
    def get_pending_recommendations(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[CreatorRecommendation]:
        return CreatorRecommendationRepository.get_pending_recommendations(
            db, creator_id, limit=limit,
        )

    @staticmethod
    def get_success_rate(
        db: Session,
        creator_id: int,
    ) -> dict:
        total_completed = CreatorRecommendationRepository.count_by_creator_and_status(
            db, creator_id, "completed",
        )
        total_rejected = CreatorRecommendationRepository.count_by_creator_and_status(
            db, creator_id, "rejected",
        )
        total = total_completed + total_rejected
        rate = CreatorRecommendationRepository.get_success_rate(db, creator_id)

        return {
            "total_completed": total_completed,
            "total_rejected": total_rejected,
            "total_outcome_known": total,
            "success_rate": round(rate, 4),
        }

    @staticmethod
    def sync_recommendations(
        db: Session,
        creator_id: int,
    ) -> dict:
        expired = CreatorRecommendationService.expire_old_recommendations(db, creator_id)
        generated = CreatorRecommendationService.generate_for_creator(db, creator_id)

        return {
            "expired": expired,
            "generated": len(generated),
            "recommendation_ids": [r.id for r in generated],
        }


def _recommendation_type_to_experiment_type(rec_type: str) -> str:
    mapping = {
        "content_strategy": "general",
        "winning_pattern": "style",
        "audience_insight": "audience_targeting",
        "structure_insight": "structure_pattern",
        "topic_suggestion": "topic",
        "hook_optimization": "hook_type",
        "cta_strategy": "cta_strategy",
    }
    return mapping.get(rec_type, "general")
