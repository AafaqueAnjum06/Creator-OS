from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.channel_repository import ChannelRepository
from app.repositories.creator_decision_scores_repository import (
    CreatorDecisionScoresRepository,
)
from app.services.intelligence_v2.autonomous_strategist_service import (
    AutonomousStrategistService,
)
from app.services.intelligence_v2.decision_engine_v2_service import (
    DecisionEngineV2Service,
)
from app.services.intelligence_v2.evidence_engine_v2_service import (
    EvidenceEngineV2Service,
)
from app.services.intelligence_v2.prediction_platform_service import (
    PredictionPlatformService,
)
from app.services.intelligence_v2.validation_framework_service import (
    ValidationFrameworkService,
)

EXECUTIVE_INTELLIGENCE_VERSION = "2.0"


class ExecutiveIntelligenceV2Service:

    @staticmethod
    def get_executive_intelligence(db: Session, creator_id: int) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        if not channels: return {"error": "no_channel", "message": "Connect a YouTube channel to get started"}

        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineV2Service.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)

        scores = scores_record.scores if scores_record else {}
        baseline = EvidenceEngineV2Service.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineV2Service.get_recent_performance_trend(db, creator_id)

        briefing = AutonomousStrategistService.generate_executive_briefing(db, creator_id)
        opportunities = AutonomousStrategistService.detect_opportunities(db, creator_id)
        risks = AutonomousStrategistService.detect_risks(db, creator_id)

        prediction_next = PredictionPlatformService.predict_next_upload(db, creator_id)
        prediction_month = PredictionPlatformService.predict_next_month(db, creator_id)
        prediction_trajectory = PredictionPlatformService.predict_growth_trajectory(db, creator_id)

        intelligence_object = {
            "current_situation": briefing.get("current_situation", "Analysis complete"),
            "what_changed": briefing.get("what_changed", "New data processed"),
            "why": briefing.get("why", "Scheduled intelligence cycle"),
            "biggest_opportunity": opportunities[0] if opportunities else None,
            "biggest_risk": risks[0] if risks else None,
            "next_action": opportunities[0]["title"] if opportunities else "Upload more content consistently",
            "supporting_evidence": {
                "opportunities": opportunities,
                "risks": risks,
                "baseline": baseline,
                "trend": trend,
                "scores_summary": {
                    key: scores.get(key, {}).get("score", 0) if isinstance(scores.get(key), dict) else 0.0
                    for key in ["momentum", "topic_opportunity", "growth_risk", "burnout_risk",
                                "content_decay_rate", "upload_consistency", "evergreen", "virality_probability"]
                },
            },
            "expected_outcome": opportunities[0].get("expected_impact") if opportunities else "Sustained growth trajectory",
            "confidence": ExecutiveIntelligenceV2Service._compute_confidence(baseline),
            "tradeoffs": "Focusing on one opportunity may delay others",
            "predictions": {
                "next_upload": ExecutiveIntelligenceV2Service._sanitize(prediction_next),
                "next_month": ExecutiveIntelligenceV2Service._sanitize(prediction_month),
                "growth_trajectory": ExecutiveIntelligenceV2Service._sanitize(prediction_trajectory),
            },
            "alternative_strategies": [o["title"] for o in opportunities[1:4]] if len(opportunities) >= 2 else [],
            "channel": {
                "id": channels[0].id,
                "title": channels[0].title,
                "subscribers": channels[0].subscriber_count or 0,
                "videos": channels[0].video_count or 0,
                "views": channels[0].view_count or 0,
            },
            "intelligence_version": EXECUTIVE_INTELLIGENCE_VERSION,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

        valid = ValidationFrameworkService.validate_intelligence_object(intelligence_object)
        if not valid:
            logger.warning("ExecutiveIntelligenceV2: validation failed for creator_id=%d", creator_id)

        logger.info("ExecutiveIntelligenceV2: generated for creator_id=%d", creator_id)
        return intelligence_object

    @staticmethod
    def _compute_confidence(baseline: dict) -> float:
        total = baseline.get("total_videos", 0)
        if total < 3: return 0.3
        if total < 10: return 0.5
        if total < 30: return 0.7
        return min(0.85 + (total / 500) * 0.1, 0.95)

    @staticmethod
    def _sanitize(prediction: Any) -> Any:
        if isinstance(prediction, dict) and "error" in prediction:
            return {"available": False, "reason": prediction.get("message", prediction.get("error", "insufficient data"))}
        return {"available": True, "data": prediction}
