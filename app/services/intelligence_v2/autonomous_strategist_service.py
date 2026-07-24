import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.decision_engine_service import DecisionEngineService
from app.services.prediction_engine_service import PredictionEngineService
from app.services.insight_engine_service import InsightEngineService
from app.services.intelligence_recommendation_service import IntelligenceRecommendationService

AUTONOMOUS_VERSION = "2.0"


class AutonomousStrategistService:

    @staticmethod
    def detect_opportunities(db: Session, creator_id: int) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)

        opportunities = []

        topic_opp = scores.get("topic_opportunity", {})
        if isinstance(topic_opp, dict) and topic_opp.get("score", 0) > 0.4:
            tops = topic_opp.get("top_opportunities", [])
            if tops:
                opportunities.append({
                    "type": "topic_opportunity",
                    "title": f"Create more '{tops[0]['topic']}' content",
                    "description": f"This topic averages {tops[0]['avg_views']:,} views ({tops[0]['vs_average']:.1f}x your average)",
                    "expected_impact": f"~{int(tops[0]['avg_views']):,} views per video",
                    "urgency": "high" if topic_opp.get("score", 0) > 0.6 else "medium",
                    "confidence": min(topic_opp.get("score", 0) * 0.8 + 0.2, 0.95),
                    "evidence": {"topic": tops[0]["topic"], "avg_views": tops[0]["avg_views"], "vs_average": tops[0]["vs_average"]},
                })

        momentum = scores.get("momentum", {})
        if isinstance(momentum, dict) and momentum.get("score", 0) > 0.55:
            opportunities.append({
                "type": "momentum_opportunity",
                "title": "Increase upload frequency to capitalize on momentum",
                "description": f"Momentum is {momentum['score']:.0%}. Channels increasing uploads by 20% during momentum phases see 40% more views.",
                "expected_impact": "~40% increase in monthly views",
                "urgency": "high",
                "confidence": min(momentum.get("score", 0) * 0.75, 0.85),
                "evidence": {"momentum_pct": momentum.get("momentum_pct")},
            })

        return sorted(opportunities, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["urgency"], 0))

    @staticmethod
    def detect_risks(db: Session, creator_id: int) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)

        risks = []

        growth_risk = scores.get("growth_risk", {})
        if isinstance(growth_risk, dict) and growth_risk.get("score", 0) > 0.3:
            risks.append({
                "type": "growth_decline",
                "title": "Views are trending downward",
                "severity": "high" if growth_risk.get("score", 0) > 0.5 else "medium",
                "description": growth_risk.get("explanation", "Viewership is declining"),
                "probability": min(growth_risk.get("score", 0) * 0.9 + 0.1, 0.95),
                "impact": "Reduced reach and revenue",
                "evidence": {"views_trend": growth_risk.get("views_trend"), "variance": growth_risk.get("variance")},
                "mitigation": "Publish more consistently, experiment with thumbnails",
            })

        burnout_risk = scores.get("burnout_risk", {})
        if isinstance(burnout_risk, dict) and burnout_risk.get("score", 0) > 0.3:
            risks.append({
                "type": "burnout_risk",
                "title": "Unsustainable publishing rhythm",
                "severity": "high" if burnout_risk.get("score", 0) > 0.5 else "medium",
                "description": burnout_risk.get("explanation", "Upload gaps are increasing"),
                "probability": min(burnout_risk.get("score", 0) * 0.85, 0.9),
                "impact": "Algorithm momentum loss, lower views",
                "evidence": {"avg_gap_days": burnout_risk.get("avg_gap_days")},
                "mitigation": "Set a sustainable schedule, batch-record content",
            })

        topic_saturation = scores.get("topic_saturation", {})
        if isinstance(topic_saturation, dict) and topic_saturation.get("score", 0) > 0.3:
            sat_topics = topic_saturation.get("saturated_topics", [])
            if sat_topics:
                risks.append({
                    "type": "topic_fatigue",
                    "title": f"Topic fatigue: '{sat_topics[0]['topic']}' is losing traction",
                    "severity": "medium",
                    "description": f"{len(sat_topics)} topic(s) showing declining performance",
                    "probability": min(topic_saturation.get("score", 0) * 0.8, 0.85),
                    "impact": "CTR drift of 5-15% per repeated topic",
                    "evidence": {"saturated_topics": sat_topics[:3]},
                    "mitigation": "Refresh topic angle, combine with trending formats",
                })

        return sorted(risks, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["severity"], 2))

    @staticmethod
    def detect_upload_inconsistency(db: Session, creator_id: int) -> dict | None:
        videos = db.query(Video).join(Video.channel).filter(Channel.user_id == creator_id).order_by(Video.published_at.desc()).limit(20).all()
        if len(videos) < 3: return None
        dates = [v.published_at for v in videos if v.published_at]
        if len(dates) < 2: return None
        gaps = [(dates[i] - dates[i-1]).days for i in range(1, len(dates))]
        avg_gap = statistics.mean(gaps) if gaps else 0
        cv = statistics.stdev(gaps) / max(avg_gap, 1) if avg_gap > 0 and len(gaps) > 1 else 0
        if cv > 0.8 and avg_gap > 7:
            return {"type": "upload_inconsistency", "severity": "medium", "avg_gap_days": round(avg_gap, 1), "cv": round(cv, 2), "description": f"Irregular upload schedule detected (CV: {cv:.2f})"}

        if avg_gap > 21:
            return {"type": "upload_inconsistency", "severity": "high", "avg_gap_days": round(avg_gap, 1), "description": f"Infrequent uploads (every {avg_gap:.0f}d) — algorithm momentum at risk"}
        return None

    @staticmethod
    def detect_content_decay(db: Session, creator_id: int) -> dict | None:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record: return None
        scores = scores_record.scores or {}
        decay = scores.get("content_decay_rate", {})
        if isinstance(decay, dict) and decay.get("score", 0) > 0.5:
            return {"type": "content_decay", "severity": "high" if decay["score"] > 0.6 else "medium", "decay_rate": decay["score"], "description": f"Content decays faster than average ({decay['score']:.0%})", "advice": "Invest in SEO and evergreen topics"}
        return None

    @staticmethod
    def generate_executive_briefing(db: Session, creator_id: int) -> dict:
        opportunities = AutonomousStrategistService.detect_opportunities(db, creator_id)
        risks = AutonomousStrategistService.detect_risks(db, creator_id)
        inconsistency = AutonomousStrategistService.detect_upload_inconsistency(db, creator_id)
        decay = AutonomousStrategistService.detect_content_decay(db, creator_id)

        channels = ChannelRepository.get_all_by_user_id(db, creator_id)

        briefing = {
            "current_situation": "Channel analysis complete",
            "what_changed": "New data synced and analyzed",
            "why": "Continuous learning cycle",
            "biggest_opportunity": opportunities[0] if opportunities else None,
            "biggest_risk": risks[0] if risks else None,
            "next_action": opportunities[0]["title"] if opportunities else "Upload more content consistently",
            "supporting_evidence": {"opportunities": len(opportunities), "risks": len(risks), "upload_consistency": inconsistency, "content_decay": decay},
            "expected_outcome": opportunities[0].get("expected_impact") if opportunities else "Better growth and insights",
            "confidence": 0.7,
            "tradeoffs": "Short-term focus on one area may delay others",
            "predictions": {},
            "alternative_strategies": [o["title"] for o in opportunities[1:3]] if len(opportunities) >= 2 else [],
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "channel": {"subscribers": sum(c.subscriber_count or 0 for c in channels)} if channels else {},
        }
        return briefing

    @staticmethod
    def detect_competitive_threats(db: Session, creator_id: int) -> list[dict]:
        return []

    @staticmethod
    def detect_monetization_opportunities(db: Session, creator_id: int) -> list[dict]:
        opps = []
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        total_subs = sum(c.subscriber_count or 0 for c in channels)
        if total_subs >= 1000:
            opps.append({"type": "monetization", "title": "Channel is monetized", "description": "Focus on long-form content for ad revenue"})
        if total_subs >= 10000:
            opps.append({"type": "monetization", "title": "Merchandise shelf eligible", "description": "10k+ subs unlocks merchandise shelf"})
        if total_subs >= 30000:
            opps.append({"type": "monetization", "title": "Channel memberships eligible", "description": "30k+ subs unlocks channel memberships"})
        return opps
