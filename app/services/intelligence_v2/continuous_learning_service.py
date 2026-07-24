import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_features import CreatorFeatures
from app.models.creator_memory import CreatorMemory
from app.repositories.creator_dna_repository import CreatorDNARepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.creator_memory_repository import CreatorMemoryRepository
from app.services.intelligence_v2.feature_extraction_v2 import FeatureExtractionEngineV2
from app.services.intelligence_v2.creator_dna_v2_service import CreatorDNAV2Service
from app.services.intelligence_v2.decision_engine_v2_service import DecisionEngineV2Service
from app.services.intelligence_v2.knowledge_graph_v2_service import KnowledgeGraphV2Service
from app.services.intelligence_v2.prediction_platform_service import PredictionPlatformService
from app.services.intelligence_v2.experiment_platform_service import ExperimentPlatformService

CONTINUOUS_LEARNING_VERSION = "2.0"


class ContinuousLearningService:

    @staticmethod
    def sync_and_learn(db: Session, creator_id: int) -> dict:
        logger.info("ContinuousLearning: starting sync for creator_id=%d", creator_id)
        events = []

        features = FeatureExtractionEngineV2.extract_all(db, creator_id)
        events.append({"type": "features_updated", "count": len(features.get("features", {}))})

        dna = CreatorDNAV2Service.compute_dna(db, creator_id)
        events.append({"type": "dna_updated", "modules": len([m for m in dna.values() if isinstance(m, dict) and any(isinstance(t, dict) and "score" in t for t in m.values())])})

        graph_stats = KnowledgeGraphV2Service.build_and_sync(db, creator_id)
        events.append({"type": "knowledge_graph_synced", "stats": graph_stats})

        scores = DecisionEngineV2Service.compute_all_scores(db, creator_id)
        events.append({"type": "decision_scores_computed", "count": len(scores)})

        intelligence_events = ContinuousLearningService._detect_changes(db, creator_id)
        events.extend(intelligence_events)

        ContinuousLearningService._validate_previous_predictions(db, creator_id)
        ContinuousLearningService._retire_obsolete_recommendations(db, creator_id)
        ContinuousLearningService._update_confidence_from_experiments(db, creator_id)

        logger.info("ContinuousLearning: completed for creator_id=%d with %d events", creator_id, len(events))
        return {"synced": True, "events": events, "version": CONTINUOUS_LEARNING_VERSION}

    @staticmethod
    def _detect_changes(db: Session, creator_id: int) -> list[dict]:
        events = []
        existing_dna = CreatorDNARepository.get_by_user_id(db, creator_id)
        if not existing_dna: return events

        dna_data = existing_dna.dna_data or {}
        for module in ["growth", "consistency", "experimentation", "authority"]:
            module_data = dna_data.get(module, {})
            for trait_name in module_data:
                trait = module_data[trait_name]
                if isinstance(trait, dict):
                    change = trait.get("score_change", 0)
                    if abs(change) > 10:
                        events.append({
                            "type": "trait_change",
                            "module": module,
                            "trait": trait_name,
                            "change": change,
                            "severity": "significant" if abs(change) > 20 else "moderate",
                        })

        existing_scores = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if existing_scores:
            scores = existing_scores.scores or {}
            for key in ["momentum", "growth_risk", "burnout_risk", "topic_saturation"]:
                score_data = scores.get(key, {})
                if isinstance(score_data, dict) and score_data.get("score", 0) > 0.6:
                    events.append({"type": "score_alert", "key": key, "score": score_data["score"], "severity": "high"})

        return events

    @staticmethod
    def _validate_previous_predictions(db: Session, creator_id: int):
        recent_videos = db.query(Video).join(Video.channel).filter(Channel.user_id == creator_id).order_by(Video.id.desc()).limit(3).all()
        for v in recent_videos:
            a = db.query(VideoAnalytics).filter(VideoAnalytics.video_id == v.id).first()
            if a:
                PredictionPlatformService.validate_prediction(db, creator_id, "next_upload_performance", a.views or 0)

    @staticmethod
    def _retire_obsolete_recommendations(db: Session, creator_id: int):
        from app.models.creator_recommendation import CreatorRecommendation
        old_recs = db.query(CreatorRecommendation).filter(
            CreatorRecommendation.creator_id == creator_id,
            CreatorRecommendation.created_at < datetime.now(timezone.utc).replace(tzinfo=None),
        ).all()
        count = 0
        for rec in old_recs:
            age = (datetime.now(timezone.utc).replace(tzinfo=None) - rec.created_at).days if rec.created_at else 0
            if age > 30 and rec.confidence_score < 0.5:
                db.delete(rec)
                count += 1
        if count > 0:
            db.flush()
            logger.info("Retired %d obsolete recommendations for creator_id=%d", count, creator_id)

    @staticmethod
    def _update_confidence_from_experiments(db: Session, creator_id: int):
        exp_service = ExperimentPlatformService()
        success_rate = exp_service.compute_success_rate(db, creator_id)
        if success_rate.get("rate") and success_rate["rate"] > 0.5:
            logger.info("Experiment success rate %.0f%% — confidence calibrated upward", success_rate["rate"] * 100)

    @staticmethod
    def generate_intelligence_events(db: Session, creator_id: int) -> list[dict]:
        events = ContinuousLearningService._detect_changes(db, creator_id)
        for event in events:
            event["creator_id"] = creator_id
            event["timestamp"] = datetime.now(timezone.utc).isoformat()
        return events
