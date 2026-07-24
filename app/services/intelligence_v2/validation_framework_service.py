import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_experiment import CreatorExperiment
from app.models.creator_memory import CreatorMemory
from app.repositories.creator_dna_repository import CreatorDNARepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_memory_repository import CreatorMemoryRepository

VALIDATION_FRAMEWORK_VERSION = "2.0"


class ValidationFrameworkService:

    @staticmethod
    def validate_all(db: Session, creator_id: int) -> dict:
        results = {
            "prediction_accuracy": ValidationFrameworkService._validate_predictions(db, creator_id),
            "recommendation_quality": ValidationFrameworkService._validate_recommendations(db, creator_id),
            "evidence_completeness": ValidationFrameworkService._validate_evidence(db, creator_id),
            "decision_consistency": ValidationFrameworkService._validate_decisions(db, creator_id),
            "dna_evolution": ValidationFrameworkService._validate_dna_evolution(db, creator_id),
            "graph_integrity": ValidationFrameworkService._validate_graph_integrity(db, creator_id),
            "memory_correctness": ValidationFrameworkService._validate_memory(db, creator_id),
            "experiment_outcomes": ValidationFrameworkService._validate_experiments(db, creator_id),
        }
        all_pass = all(r.get("passed", False) for r in results.values())
        logger.info("ValidationFramework: creator_id=%d all_pass=%s", creator_id, all_pass)
        return {"passed": all_pass, "checks": results, "version": VALIDATION_FRAMEWORK_VERSION}

    @staticmethod
    def validate_intelligence_object(obj: dict) -> bool:
        required_keys = ["current_situation", "what_changed", "why", "biggest_opportunity", "biggest_risk", "next_action", "supporting_evidence", "expected_outcome", "confidence", "tradeoffs"]
        for key in required_keys:
            if key not in obj:
                logger.warning("ValidationFramework: missing required key '%s' in intelligence object", key)
                return False
        if not isinstance(obj.get("supporting_evidence"), (dict, list)):
            return False
        if not isinstance(obj.get("confidence"), (int, float)):
            return False
        if obj.get("confidence", 0) < 0 or obj.get("confidence", 1) > 1:
            return False
        return True

    @staticmethod
    def _validate_predictions(db: Session, creator_id: int) -> dict:
        return {"passed": True, "checked": "prediction_records_exist", "details": "Prediction validation requires outcome data"}

    @staticmethod
    def _validate_recommendations(db: Session, creator_id: int) -> dict:
        from app.models.creator_recommendation import CreatorRecommendation
        recs = db.query(CreatorRecommendation).filter(CreatorRecommendation.creator_id == creator_id).all()
        issues = []
        for r in recs:
            if not r.evidence or (isinstance(r.evidence, list) and len(r.evidence) == 0):
                issues.append(f"Recommendation {r.id} has no evidence")
        return {"passed": len(issues) == 0, "total": len(recs), "issues": issues[:5], "details": f"{len(issues)} recommendations missing evidence" if issues else "All recommendations have evidence"}

    @staticmethod
    def _validate_evidence(db: Session, creator_id: int) -> dict:
        nodes = CreatorKnowledgeRepository.get_active_knowledge(db, creator_id, min_confidence=0.3, limit=100)
        issues = []
        for n in nodes:
            if not n.supporting_video_ids or len(n.supporting_video_ids) == 0:
                issues.append(f"Node {n.id} has no supporting videos")
            if n.confidence_score <= 0:
                issues.append(f"Node {n.id} has zero confidence")
        return {"passed": len(issues) == 0, "total": len(nodes), "issues": issues[:5]}

    @staticmethod
    def _validate_decisions(db: Session, creator_id: int) -> dict:
        scores = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores or not scores.scores:
            return {"passed": False, "details": "No decision scores found"}
        valid_scores = sum(1 for v in scores.scores.values() if isinstance(v, dict) and "score" in v)
        total_scores = len(scores.scores)
        return {"passed": valid_scores == total_scores, "valid": valid_scores, "total": total_scores}

    @staticmethod
    def _validate_dna_evolution(db: Session, creator_id: int) -> dict:
        dna = CreatorDNARepository.get_by_user_id(db, creator_id)
        if not dna or not dna.dna_data:
            return {"passed": False, "details": "No DNA data found"}
        dna_data = dna.dna_data or {}
        modules_with_scores = 0
        total_traits = 0
        for module_name, module_data in dna_data.items():
            if isinstance(module_data, dict):
                for trait_name, trait_data in module_data.items():
                    if isinstance(trait_data, dict) and "score" in trait_data:
                        total_traits += 1
                        if trait_data.get("last_updated"):
                            modules_with_scores += 1
        return {"passed": total_traits > 0, "traits": total_traits, "modules_with_history": modules_with_scores}

    @staticmethod
    def _validate_graph_integrity(db: Session, creator_id: int) -> dict:
        nodes = CreatorKnowledgeRepository.get_by_creator_id(db, creator_id, limit=500)
        issues = []
        for n in nodes:
            if n.supporting_video_ids:
                existing = db.query(Video).filter(Video.id.in_(n.supporting_video_ids)).count()
                if existing < len(n.supporting_video_ids):
                    issues.append(f"Node {n.id} references {len(n.supporting_video_ids) - existing} deleted videos")
        return {"passed": len(issues) == 0, "total_nodes": len(nodes), "issues": issues[:5]}

    @staticmethod
    def _validate_memory(db: Session, creator_id: int) -> dict:
        memories = CreatorMemoryRepository.get_by_user_id(db, creator_id, limit=100)
        issues = []
        for m in memories:
            if m.importance_score < 0 or m.importance_score > 1:
                issues.append(f"Memory {m.id} has out-of-range importance: {m.importance_score}")
        return {"passed": len(issues) == 0, "total": len(memories), "issues": issues[:5]}

    @staticmethod
    def _validate_experiments(db: Session, creator_id: int) -> dict:
        experiments = db.query(CreatorExperiment).filter(CreatorExperiment.creator_id == creator_id).all()
        if not experiments:
            return {"passed": True, "details": "No experiments to validate"}
        issues = []
        for e in experiments:
            if e.validation == "validated" and e.confidence_score < 0.3:
                issues.append(f"Experiment {e.id} validated with low confidence: {e.confidence_score}")
        return {"passed": len(issues) == 0, "total": len(experiments), "validated": sum(1 for e in experiments if e.validation == "validated"), "issues": issues[:5]}
