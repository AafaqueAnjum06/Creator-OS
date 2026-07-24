import statistics
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_experiment import CreatorExperiment
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.creator_experiment_repository import CreatorExperimentRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_recommendation_repository import CreatorRecommendationRepository
from app.services.creator_memory_service import CreatorMemoryService
from app.services.pattern_detection_service import _get_recency_days


MIN_ANALYTICS_FOR_BASELINE = 3
DEFAULT_CONFIDENCE = 0.5


def _get_creator_baseline(db: Session, creator_id: int) -> dict:
    videos_with_analytics = (
        db.query(VideoAnalytics)
        .join(Video, Video.id == VideoAnalytics.video_id)
        .join(Video.channel)
        .filter(Video.channel.has(user_id=creator_id))
        .all()
    )

    if len(videos_with_analytics) < MIN_ANALYTICS_FOR_BASELINE:
        return {
            "avg_views": 0.0,
            "avg_likes": 0.0,
            "avg_comments": 0.0,
            "sample_count": len(videos_with_analytics),
        }

    views = [va.views for va in videos_with_analytics if va.views]
    likes = [va.likes for va in videos_with_analytics if va.likes]
    comments = [va.comments for va in videos_with_analytics if va.comments]

    return {
        "avg_views": statistics.mean(views) if views else 0.0,
        "avg_likes": statistics.mean(likes) if likes else 0.0,
        "avg_comments": statistics.mean(comments) if comments else 0.0,
        "sample_count": len(videos_with_analytics),
    }


def _evaluate_performance_signal(
    actual_value: float,
    baseline_value: float,
    expected_direction: str,
) -> tuple[str, float]:
    if baseline_value <= 0:
        return "insufficient_data", 0.0

    ratio = actual_value / baseline_value

    if expected_direction == "higher":
        if ratio >= 1.3:
            return "validated", min(ratio / 3.0, 1.0)
        elif ratio >= 1.05:
            return "partially_validated", 0.5
        elif ratio <= 0.7:
            return "failed", max(ratio / 2.0, 0.1)
        else:
            return "neutral", 0.3

    elif expected_direction == "lower":
        if ratio <= 0.7:
            return "validated", min(1.0 / max(ratio, 0.1) / 3.0, 1.0)
        elif ratio <= 0.95:
            return "partially_validated", 0.5
        elif ratio >= 1.3:
            return "failed", max(0.5 / ratio, 0.1)
        else:
            return "neutral", 0.3

    else:
        return "insufficient_data", 0.0


def _aggregate_validation(
    signals: list[tuple[str, float]],
) -> tuple[str, float]:
    if not signals:
        return "insufficient_data", 0.0

    validated_count = sum(1 for s, _ in signals if s == "validated")
    partial_count = sum(1 for s, _ in signals if s == "partially_validated")
    failed_count = sum(1 for s, _ in signals if s == "failed")
    neutral_count = sum(1 for s, _ in signals if s == "neutral")

    if validated_count > failed_count and validated_count >= neutral_count:
        confidences = [c for s, c in signals if s == "validated"]
        avg_conf = statistics.mean(confidences) if confidences else DEFAULT_CONFIDENCE
        return "validated", min(avg_conf * 1.1, 1.0)

    if failed_count > validated_count and failed_count >= neutral_count:
        confidences = [c for s, c in signals if s == "failed"]
        avg_conf = statistics.mean(confidences) if confidences else DEFAULT_CONFIDENCE
        return "failed", min(avg_conf, 1.0)

    if partial_count > 0 or neutral_count > 0:
        return "partially_validated", DEFAULT_CONFIDENCE

    return "insufficient_data", 0.0


def _build_expected_direction(experiment: CreatorExperiment) -> str:
    expected = experiment.expected_outcome or {}
    direction = expected.get("views_comparison", "higher")
    if direction in ("higher", "lower"):
        return direction
    return "higher"


def _build_learning_claim(
    experiment: CreatorExperiment,
    validation: str,
    confidence: float,
) -> str:
    exp_type = experiment.experiment_type.replace("_", " ")
    hypothesis = experiment.hypothesis

    if validation == "validated":
        return (
            f"Experiment validated: {exp_type} hypothesis "
            f"\"{hypothesis}\" confirmed by performance data"
        )
    elif validation == "partially_validated":
        return (
            f"Experiment partially validated: {exp_type} hypothesis "
            f"\"{hypothesis}\" shows mixed results"
        )
    elif validation == "failed":
        return (
            f"Experiment refuted: {exp_type} hypothesis "
            f"\"{hypothesis}\" did not improve performance"
        )
    else:
        return (
            f"Experiment inconclusive: {exp_type} hypothesis "
            f"\"{hypothesis}\" needs more data"
        )


def _build_memory_content_from_experiment(
    experiment: CreatorExperiment,
    validation: str,
) -> str:
    parts = [
        f"Experiment: {experiment.hypothesis}",
        f"Type: {experiment.experiment_type}",
        f"Result: {validation}",
    ]
    if experiment.learning_summary:
        parts.append(f"Learning: {experiment.learning_summary}")
    if experiment.video_id:
        parts.append(f"Video: {experiment.video_id}")
    return " | ".join(parts)


def _validation_to_knowledge_type(validation: str) -> str | None:
    mapping = {
        "validated": "winning_pattern",
        "partially_validated": "content_strategy",
        "failed": "losing_pattern",
    }
    return mapping.get(validation)


class CreatorExperimentService:

    @staticmethod
    def create_experiment(
        db: Session,
        *,
        creator_id: int,
        experiment_type: str,
        hypothesis: str,
        video_id: int | None = None,
        expected_outcome: dict | None = None,
    ) -> CreatorExperiment:
        if experiment_type not in CreatorExperiment.EXPERIMENT_TYPES:
            raise ValueError(
                f"Invalid experiment_type '{experiment_type}'. "
                f"Must be one of: {', '.join(sorted(CreatorExperiment.EXPERIMENT_TYPES))}"
            )

        if video_id:
            video = db.query(Video).filter(Video.id == video_id).first()
            if not video:
                raise ValueError(f"Video not found: video_id={video_id}")

        existing = (
            db.query(CreatorExperiment)
            .filter(
                CreatorExperiment.creator_id == creator_id,
                CreatorExperiment.video_id == video_id,
                CreatorExperiment.hypothesis == hypothesis,
                CreatorExperiment.status.in_(["planned", "in_progress"]),
            )
            .first()
        )
        if existing:
            logger.debug(
                "Duplicate experiment skipped for creator_id=%d, video_id=%s",
                creator_id, video_id,
            )
            return existing

        experiment = CreatorExperimentRepository.create(
            db,
            creator_id=creator_id,
            experiment_type=experiment_type,
            hypothesis=hypothesis,
            video_id=video_id,
            expected_outcome=expected_outcome or {},
        )

        logger.info(
            "Experiment created id=%d type=%s for creator_id=%d",
            experiment.id, experiment_type, creator_id,
        )

        return experiment

    @staticmethod
    def evaluate_experiment(
        db: Session,
        experiment_id: int,
    ) -> dict:
        experiment = CreatorExperimentRepository.get_by_id(db, experiment_id)
        if not experiment:
            raise ValueError(f"Experiment not found: id={experiment_id}")

        if not experiment.video_id:
            raise ValueError(
                f"Experiment id={experiment_id} has no video_id, cannot evaluate"
            )

        analytics = (
            db.query(VideoAnalytics)
            .filter(VideoAnalytics.video_id == experiment.video_id)
            .first()
        )
        if not analytics:
            raise ValueError(
                f"No analytics found for video_id={experiment.video_id}"
            )

        baseline = _get_creator_baseline(db, experiment.creator_id)
        if baseline["sample_count"] < MIN_ANALYTICS_FOR_BASELINE:
            CreatorExperimentRepository.update(
                db,
                experiment,
                status="failed",
                actual_outcome={
                    "views": analytics.views,
                    "likes": analytics.likes,
                    "comments": analytics.comments,
                    "error": "insufficient_baseline_data",
                    "baseline_sample_count": baseline["sample_count"],
                },
                evaluated_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            logger.warning(
                "Experiment id=%d evaluation failed: insufficient baseline data (sample_count=%d)",
                experiment_id, baseline["sample_count"],
            )
            return {
                "experiment_id": experiment.id,
                "status": "failed",
                "validation": None,
                "confidence_score": 0.0,
                "error": "insufficient_baseline_data",
            }

        expected_direction = _build_expected_direction(experiment)

        signals = []

        views_signal, views_conf = _evaluate_performance_signal(
            float(analytics.views), baseline["avg_views"], expected_direction,
        )
        signals.append((views_signal, views_conf))

        if baseline["avg_likes"] > 0:
            likes_signal, likes_conf = _evaluate_performance_signal(
                float(analytics.likes), baseline["avg_likes"], expected_direction,
            )
            signals.append((likes_signal, likes_conf))

        if baseline["avg_comments"] > 0:
            comments_signal, comments_conf = _evaluate_performance_signal(
                float(analytics.comments), baseline["avg_comments"], expected_direction,
            )
            signals.append((comments_signal, comments_conf))

        validation, confidence = _aggregate_validation(signals)

        actual_outcome = {
            "views": analytics.views,
            "likes": analytics.likes,
            "comments": analytics.comments,
            "avg_views": round(baseline["avg_views"], 2),
            "avg_likes": round(baseline["avg_likes"], 2),
            "avg_comments": round(baseline["avg_comments"], 2),
            "views_ratio": (
                round(analytics.views / baseline["avg_views"], 4)
                if baseline["avg_views"] > 0 else 0
            ),
            "signals": [
                {"metric": "views", "result": signals[0][0]},
            ],
        }
        if len(signals) > 1:
            actual_outcome["signals"].append(
                {"metric": "likes", "result": signals[1][0]},
            )
        if len(signals) > 2:
            actual_outcome["signals"].append(
                {"metric": "comments", "result": signals[2][0]},
            )

        CreatorExperimentRepository.update(
            db,
            experiment,
            status="evaluated",
            validation=validation,
            confidence_score=round(confidence, 4),
            actual_outcome=actual_outcome,
            evaluated_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )

        logger.info(
            "Experiment id=%d evaluated: validation=%s confidence=%.4f",
            experiment_id, validation, confidence,
        )

        return {
            "experiment_id": experiment.id,
            "status": "evaluated",
            "validation": validation,
            "confidence_score": round(confidence, 4),
            "actual_outcome": actual_outcome,
        }

    @staticmethod
    def generate_learning(
        db: Session,
        experiment_id: int,
    ) -> dict:
        experiment = CreatorExperimentRepository.get_by_id(db, experiment_id)
        if not experiment:
            raise ValueError(f"Experiment not found: id={experiment_id}")

        if experiment.status != "evaluated":
            raise ValueError(
                f"Experiment id={experiment_id} has status '{experiment.status}', "
                f"must be 'evaluated' to generate learning"
            )

        validation = experiment.validation
        if not validation:
            raise ValueError(
                f"Experiment id={experiment_id} has no validation result"
            )

        claim = _build_learning_claim(experiment, validation, experiment.confidence_score)

        knowledge_type = _validation_to_knowledge_type(validation)
        if not knowledge_type:
            logger.info(
                "Experiment id=%d validation=%s does not map to knowledge type, skipping",
                experiment_id, validation,
            )
            return {"knowledge_created": False, "reason": "no_knowledge_type"}

        conditions = {
            "experiment_type": experiment.experiment_type,
        }

        supporting_video_ids = []
        if experiment.video_id:
            supporting_video_ids = [experiment.video_id]

        existing = CreatorKnowledgeRepository.find_matching(
            db,
            creator_id=experiment.creator_id,
            knowledge_type=knowledge_type,
            conditions=conditions,
        )

        if existing:
            merged_video_ids = list(set(
                (existing.supporting_video_ids or []) + supporting_video_ids
            ))
            new_evidence_count = len(merged_video_ids)
            recency_days = _get_recency_days(merged_video_ids, db)

            new_confidence = _compute_experiment_confidence(
                new_evidence_count,
                experiment_confidence=experiment.confidence_score,
                recency_days=recency_days,
            )

            CreatorKnowledgeRepository.update(
                db,
                existing,
                claim=claim,
                evidence_count=new_evidence_count,
                supporting_video_ids=merged_video_ids,
                confidence_score=new_confidence,
                validation_count=(existing.validation_count or 0) + 1,
                last_validated_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )

            learning_summary = claim
            CreatorExperimentRepository.update(
                db, experiment, learning_summary=learning_summary,
            )

            logger.info(
                "Learning updated from experiment id=%d, knowledge id=%d, confidence=%.4f",
                experiment_id, existing.id, new_confidence,
            )

            _sync_experiment_memory(db, experiment, validation)

            return {
                "knowledge_created": False,
                "knowledge_updated": True,
                "knowledge_id": existing.id,
                "claim": claim,
                "confidence_score": new_confidence,
            }

        recency_days = _get_recency_days(supporting_video_ids, db)
        confidence = _compute_experiment_confidence(
            len(supporting_video_ids),
            experiment_confidence=experiment.confidence_score,
            recency_days=recency_days,
        )

        impact = experiment.confidence_score * (1.0 if validation == "validated" else 0.5)

        node = CreatorKnowledgeRepository.create(
            db,
            creator_id=experiment.creator_id,
            knowledge_type=knowledge_type,
            claim=claim,
            conditions=conditions,
            evidence_count=len(supporting_video_ids),
            supporting_video_ids=supporting_video_ids,
            impact_score=round(impact, 4),
            confidence_score=round(confidence, 4),
            validation_count=1,
        )

        learning_summary = claim
        CreatorExperimentRepository.update(
            db, experiment, learning_summary=learning_summary,
        )

        logger.info(
            "Learning created from experiment id=%d, knowledge id=%d, type=%s, confidence=%.4f",
            experiment_id, node.id, knowledge_type, confidence,
        )

        _sync_experiment_memory(db, experiment, validation)

        return {
            "knowledge_created": True,
            "knowledge_updated": False,
            "knowledge_id": node.id,
            "claim": claim,
            "confidence_score": round(confidence, 4),
        }

    @staticmethod
    def evaluate_and_learn(
        db: Session,
        experiment_id: int,
    ) -> dict:
        eval_result = CreatorExperimentService.evaluate_experiment(db, experiment_id)
        if eval_result.get("error"):
            return eval_result

        if eval_result.get("validation") in ("validated", "partially_validated", "failed"):
            learning_result = CreatorExperimentService.generate_learning(
                db, experiment_id,
            )
            eval_result.update(learning_result)

            _sync_recommendation_feedback(db, experiment_id, eval_result.get("validation"))

        return eval_result

    @staticmethod
    def evaluate_pending_experiments(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        pending = CreatorExperimentRepository.get_pending_evaluation(
            db, creator_id,
        )
        results = []
        for exp in pending:
            try:
                result = CreatorExperimentService.evaluate_and_learn(db, exp.id)
                results.append(result)
                db.flush()
            except Exception as e:
                logger.error(
                    "Failed to evaluate experiment id=%d for creator_id=%d: %s",
                    exp.id, creator_id, str(e),
                )
                results.append({
                    "experiment_id": exp.id,
                    "status": "error",
                    "error": str(e),
                })
        return results


def _compute_experiment_confidence(
    evidence_count: int,
    experiment_confidence: float,
    recency_days: float = 0.0,
) -> float:
    if evidence_count < 1:
        return 0.0

    evidence_factor = min(0.6 + (evidence_count * 0.1), 1.0)

    recency_factor = max(0.0, 1.0 - (recency_days / 180.0))
    recency_weight = 0.85 + (recency_factor * 0.15)

    confidence = experiment_confidence * evidence_factor * recency_weight

    return round(min(1.0, max(0.0, confidence)), 4)


def _sync_recommendation_feedback(
    db: Session,
    experiment_id: int,
    validation: str,
):
    rec = CreatorRecommendationRepository.get_by_experiment_id(db, experiment_id)
    if not rec:
        return

    if validation in ("validated", "partially_validated", "failed"):
        CreatorRecommendationRepository.update(
            db, rec, status="completed",
        )


def _sync_experiment_memory(
    db: Session,
    experiment: CreatorExperiment,
    validation: str,
):
    if validation == "validated":
        memory_type = "successful_strategy"
    elif validation == "failed":
        memory_type = "failed_strategy"
    else:
        memory_type = "content_pattern"

    importance = 0.7 if validation == "validated" else 0.5

    content = _build_memory_content_from_experiment(experiment, validation)
    title = _build_learning_claim(experiment, validation, experiment.confidence_score)
    if len(title) > 200:
        title = title[:197] + "..."

    CreatorMemoryService.create_memory(
        db,
        user_id=experiment.creator_id,
        memory_type=memory_type,
        title=title,
        content=content,
        importance_score=importance,
        source="experiment_engine",
    )
