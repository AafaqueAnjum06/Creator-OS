from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_experiment import CreatorExperiment
from app.repositories.creator_experiment_repository import CreatorExperimentRepository

EXPERIMENT_PLATFORM_VERSION = "2.0"

EXPERIMENT_STATUSES = frozenset({
    "recommended", "hypothesis_formed", "in_progress",
    "executed", "measuring", "completed", "failed", "cancelled",
})

EXPERIMENT_VALIDATIONS = frozenset({"pending", "validated", "failed", "inconclusive"})


class ExperimentPlatformService:

    @staticmethod
    def create_from_recommendation(db: Session, creator_id: int, recommendation_type: str,
                                    title: str, hypothesis: str, expected_outcome: str) -> dict:
        experiment = CreatorExperimentRepository.create(
            db, creator_id=creator_id, experiment_type=recommendation_type,
            hypothesis=hypothesis, status="hypothesis_formed",
            validation="pending", confidence_score=0.5,
        )
        logger.info("ExperimentCreated: creator_id=%d type=%s hypothesis=%s", creator_id, recommendation_type, hypothesis[:100])
        return {"id": experiment.id, "status": "hypothesis_formed", "hypothesis": hypothesis, "type": recommendation_type}

    @staticmethod
    def start_experiment(db: Session, experiment_id: int) -> dict:
        experiment = db.query(CreatorExperiment).filter(CreatorExperiment.id == experiment_id).first()
        if not experiment: return {"error": "not_found"}
        CreatorExperimentRepository.update(db, experiment, status="in_progress")
        return {"id": experiment.id, "status": "in_progress"}

    @staticmethod
    def record_outcome(db: Session, experiment_id: int, outcome_metric: float,
                        baseline_metric: float, learning_summary: str) -> dict:
        experiment = db.query(CreatorExperiment).filter(CreatorExperiment.id == experiment_id).first()
        if not experiment: return {"error": "not_found"}

        improvement = (outcome_metric - baseline_metric) / max(baseline_metric, 1)
        validation = "validated" if improvement > 0.1 else "failed" if improvement < -0.05 else "inconclusive"
        confidence = min(abs(improvement) * 2, 0.95)

        CreatorExperimentRepository.update(
            db, experiment, status="completed", validation=validation,
            confidence_score=confidence, learning_summary=learning_summary,
        )

        logger.info("ExperimentOutcome: id=%d improvement=%f validation=%s", experiment_id, improvement, validation)
        return {"id": experiment.id, "validation": validation, "improvement": round(improvement, 3), "confidence": round(confidence, 3)}

    @staticmethod
    def get_experiment_history(db: Session, creator_id: int, limit: int = 20) -> list[dict]:
        experiments = db.query(CreatorExperiment).filter(CreatorExperiment.creator_id == creator_id).order_by(CreatorExperiment.created_at.desc()).limit(limit).all()
        return [{"id": e.id, "type": e.experiment_type, "hypothesis": e.hypothesis, "status": e.status, "validation": e.validation, "confidence": e.confidence_score, "learning": e.learning_summary, "created_at": e.created_at} for e in experiments]

    @staticmethod
    def compute_success_rate(db: Session, creator_id: int) -> dict:
        experiments = db.query(CreatorExperiment).filter(CreatorExperiment.creator_id == creator_id).all()
        if not experiments: return {"rate": None, "message": "No experiments yet"}
        validated = sum(1 for e in experiments if e.validation == "validated")
        failed = sum(1 for e in experiments if e.validation == "failed")
        total_with_outcome = validated + failed
        if total_with_outcome == 0: return {"rate": None, "message": "No completed experiments"}
        return {"rate": round(validated / total_with_outcome, 3), "validated": validated, "failed": failed, "inconclusive": sum(1 for e in experiments if e.validation == "inconclusive"), "total": len(experiments)}

    @staticmethod
    def compute_roi(db: Session, creator_id: int) -> dict:
        experiments = db.query(CreatorExperiment).filter(CreatorExperiment.creator_id == creator_id, CreatorExperiment.validation == "validated").all()
        if not experiments: return {"roi": None}
        total_impact = sum(e.confidence_score or 0 for e in experiments) / max(len(experiments), 1)
        return {"roi": round(total_impact, 3), "validated_count": len(experiments), "avg_confidence_gain": round(total_impact, 3)}
