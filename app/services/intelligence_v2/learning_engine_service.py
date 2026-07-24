from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_experiment import CreatorExperiment
from app.models.creator_recommendation import CreatorRecommendation
from app.repositories.intelligence_v2.feature_store_repository import FeatureStoreRepository

LEARNING_ENGINE_VERSION = "2.1"

EXPERIMENT_TYPES = frozenset({
    "content_format", "hook_type", "topic", "style",
    "difficulty_level", "audience_targeting", "structure_pattern",
    "cta_strategy", "general",
})

FEEDBACK_STATES = frozenset({"accepted", "ignored", "implemented", "success", "failure"})


class LearningEngineService:

    @staticmethod
    def create_experiment_from_recommendation(
        db: Session,
        creator_id: int,
        recommendation_id: int,
        experiment_type: str,
        hypothesis: str,
        expected_outcome: dict | None = None,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        if experiment_type not in EXPERIMENT_TYPES:
            experiment_type = "general"

        rec = db.query(CreatorRecommendation).filter(
            CreatorRecommendation.id == recommendation_id,
            CreatorRecommendation.creator_id == creator_id,
        ).first()

        experiment = CreatorExperiment(
            creator_id=creator_id,
            experiment_type=experiment_type,
            hypothesis=hypothesis,
            expected_outcome=expected_outcome,
            status="planned",
            confidence_score=rec.confidence_score if rec else 0.5,
        )
        db.add(experiment)
        db.flush()

        if rec:
            rec.experiment_id = experiment.id
            db.flush()

        return {
            "id": experiment.id,
            "experiment_type": experiment.experiment_type,
            "hypothesis": experiment.hypothesis,
            "status": experiment.status,
            "confidence_score": experiment.confidence_score,
            "recommendation_id": recommendation_id,
        }

    @staticmethod
    def start_experiment(
        db: Session,
        creator_id: int,
        experiment_id: int,
    ) -> dict:
        experiment = db.query(CreatorExperiment).filter(
            CreatorExperiment.id == experiment_id,
            CreatorExperiment.creator_id == creator_id,
        ).first()
        if not experiment:
            return {"error": "not_found", "message": "Experiment not found"}

        experiment.status = "in_progress"
        db.flush()

        return {
            "id": experiment.id,
            "status": experiment.status,
            "started_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def record_feedback(
        db: Session,
        creator_id: int,
        recommendation_id: int,
        feedback_type: str,
        actual_outcome: dict | None = None,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        if feedback_type not in FEEDBACK_STATES:
            return {"error": "invalid_feedback", "message": f"Feedback must be one of: {', '.join(sorted(FEEDBACK_STATES))}"}

        rec = db.query(CreatorRecommendation).filter(
            CreatorRecommendation.id == recommendation_id,
            CreatorRecommendation.creator_id == creator_id,
        ).first()
        if not rec:
            return {"error": "not_found", "message": "Recommendation not found"}

        rec.status = feedback_type
        db.flush()

        if feedback_type in ("implemented", "success") and actual_outcome:
            experiment = None
            if rec.experiment_id:
                experiment = db.query(CreatorExperiment).filter(
                    CreatorExperiment.id == rec.experiment_id,
                    CreatorExperiment.creator_id == creator_id,
                ).first()

            if experiment:
                experiment.actual_outcome = actual_outcome
                experiment.status = "evaluated"
                experiment.evaluated_at = datetime.now(timezone.utc).replace(tzinfo=None)

                if feedback_type == "success":
                    experiment.validation = "validated"
                else:
                    expected = experiment.expected_outcome or {}
                    if expected and actual_outcome:
                        experiment.validation = "partially_validated"
                    else:
                        experiment.validation = "failed"

                db.flush()

                LearningEngineService._update_confidence_from_outcome(
                    db, creator_id, rec, experiment, pipeline_execution_id
                )

        result = {
            "recommendation_id": recommendation_id,
            "feedback_type": feedback_type,
            "status": "recorded",
        }

        if rec.experiment_id:
            result["experiment_id"] = rec.experiment_id

        return result

    @staticmethod
    def compute_success_rate(
        db: Session,
        creator_id: int,
    ) -> dict:
        experiments = db.query(CreatorExperiment).filter(
            CreatorExperiment.creator_id == creator_id,
            CreatorExperiment.status == "evaluated",
        ).all()

        if not experiments:
            return {"success_rate": None, "total": 0, "validated": 0, "failed": 0}

        total = len(experiments)
        validated = sum(1 for e in experiments if e.validation == "validated")
        failed = sum(1 for e in experiments if e.validation == "failed")

        return {
            "success_rate": round(validated / total, 3) if total > 0 else 0,
            "total": total,
            "validated": validated,
            "failed": failed,
        }

    @staticmethod
    def compute_roi(
        db: Session,
        creator_id: int,
    ) -> dict:
        experiments = db.query(CreatorExperiment).filter(
            CreatorExperiment.creator_id == creator_id,
            CreatorExperiment.status == "evaluated",
        ).all()

        if not experiments:
            return {"roi": None, "total_experiments": 0}

        total_impact = 0.0
        for e in experiments:
            outcome = e.actual_outcome or {}
            if e.validation == "validated":
                impact = outcome.get("estimated_views_gained") or outcome.get("views") or 0
                if isinstance(impact, (int, float)):
                    total_impact += impact

        return {
            "roi": round(total_impact, 2),
            "total_experiments": len(experiments),
            "validated_count": sum(1 for e in experiments if e.validation == "validated"),
        }

    @staticmethod
    def _update_confidence_from_outcome(
        db: Session,
        creator_id: int,
        recommendation: CreatorRecommendation,
        experiment: CreatorExperiment,
        pipeline_execution_id: int | None = None,
    ) -> None:
        if experiment.validation == "validated":
            new_confidence = min(recommendation.confidence_score + 0.15, 0.95)
        elif experiment.validation == "partially_validated":
            new_confidence = min(recommendation.confidence_score + 0.05, 0.85)
        else:
            new_confidence = max(recommendation.confidence_score - 0.15, 0.1)

        old_confidence = recommendation.confidence_score
        recommendation.confidence_score = new_confidence
        db.flush()

        lookup_key = f"recommendation_confidence_{recommendation.recommendation_type}_{recommendation.id}"
        FeatureStoreRepository.store_feature(
            db=db,
            creator_id=creator_id,
            feature_name=lookup_key,
            feature_category="learning_engine",
            feature_version=LEARNING_ENGINE_VERSION,
            value=new_confidence,
            confidence=0.9,
            data_source="learning_engine_service",
            algorithm_version=LEARNING_ENGINE_VERSION,
            pipeline_execution_id=pipeline_execution_id,
            metadata_json={
                "recommendation_id": recommendation.id,
                "old_confidence": old_confidence,
                "new_confidence": new_confidence,
                "experiment_id": experiment.id,
                "experiment_validation": experiment.validation,
                "feedback_type": recommendation.status,
            },
        )

    @staticmethod
    def get_experiment_history(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[dict]:
        experiments = (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.creator_id == creator_id)
            .order_by(CreatorExperiment.created_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "id": e.id,
                "experiment_type": e.experiment_type,
                "hypothesis": e.hypothesis,
                "status": e.status,
                "validation": e.validation,
                "confidence_score": e.confidence_score,
                "learning_summary": e.learning_summary,
                "evaluated_at": e.evaluated_at.isoformat() if e.evaluated_at else None,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in experiments
        ]
