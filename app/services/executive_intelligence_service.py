from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.channel_repository import ChannelRepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.prediction_engine_service import PredictionEngineService
from app.services.decision_engine_service import DecisionEngineService
from app.services.insight_engine_service import InsightEngineService
from app.services.intelligence_recommendation_service import IntelligenceRecommendationService


class ExecutiveIntelligenceService:

    @staticmethod
    def get_executive_overview(
        db: Session,
        creator_id: int,
    ) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        if not channels:
            return {"error": "no_channel", "message": "Connect a YouTube channel to get started"}

        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)

        scores = scores_record.scores if scores_record else {}
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)
        knowledge = EvidenceEngineService.get_knowledge_evidence(db, creator_id, limit=5)
        experiments = EvidenceEngineService.get_experiment_evidence(db, creator_id, limit=5)
        top_videos = EvidenceEngineService.get_top_performers(db, creator_id, limit=5)
        bottom_videos = EvidenceEngineService.get_bottom_performers(db, creator_id, limit=5)

        prediction_next = PredictionEngineService.predict_next_upload(db, creator_id)
        prediction_month = PredictionEngineService.predict_next_month(db, creator_id)
        prediction_trajectory = PredictionEngineService.predict_growth_trajectory(db, creator_id)

        top_opportunity = ExecutiveIntelligenceService._find_top_opportunity(scores, baseline, top_videos)
        top_risk = ExecutiveIntelligenceService._find_top_risk(scores, baseline, trend)
        growth_blocker = ExecutiveIntelligenceService._find_growth_blocker(scores, baseline, trend)
        upload_recommendation = ExecutiveIntelligenceService._get_upload_recommendation(scores, baseline, trend)
        content_decay = ExecutiveIntelligenceService._get_content_decay_warning(scores)
        best_experiment = ExecutiveIntelligenceService._get_best_experiment(scores, experiments)
        momentum = ExecutiveIntelligenceService._get_momentum_assessment(scores)
        what_to_do_next = ExecutiveIntelligenceService._determine_next_action(
            top_opportunity, top_risk, growth_blocker, momentum
        )

        return {
            "channel": {
                "id": channels[0].id,
                "title": channels[0].title,
                "subscribers": channels[0].subscriber_count or 0,
                "videos": channels[0].video_count or 0,
                "views": channels[0].view_count or 0,
                "last_intelligence_updated_at": channels[0].last_intelligence_updated_at,
            },
            "what_to_do_next": what_to_do_next,
            "top_opportunity": top_opportunity,
            "top_risk": top_risk,
            "growth_blocker": growth_blocker,
            "upload_recommendation": upload_recommendation,
            "content_decay": content_decay,
            "best_experiment": best_experiment,
            "momentum": momentum,
            "predictions": {
                "next_upload": ExecutiveIntelligenceService._sanitize_prediction(prediction_next),
                "next_month": ExecutiveIntelligenceService._sanitize_prediction(prediction_month),
                "growth_trajectory": ExecutiveIntelligenceService._sanitize_prediction(prediction_trajectory),
            },
            "evidence": {
                "baseline": baseline,
                "trend": trend,
                "top_videos": top_videos[:3],
                "knowledge_nodes": knowledge[:3],
            },
            "scores_summary": {
                key: scores.get(key, {}).get("score", 0) if isinstance(scores.get(key), dict) else 0.0
                for key in [
                    "momentum", "topic_opportunity", "series_opportunity",
                    "growth_risk", "burnout_risk", "content_decay_rate",
                    "upload_consistency", "evergreen", "virality_probability",
                    "retention_opportunity", "ctr_opportunity", "content_gap",
                ]
            },
            "confidence": ExecutiveIntelligenceService._compute_overall_confidence(baseline),
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _find_top_opportunity(scores: dict, baseline: dict, top_videos: list) -> dict | None:
        candidates = []

        topic_opp = scores.get("topic_opportunity", {})
        if isinstance(topic_opp, dict) and topic_opp.get("score", 0) > 0.3:
            tops = topic_opp.get("top_opportunities", [])
            if tops:
                candidates.append({
                    "type": "topic_opportunity",
                    "title": f"Create more '{tops[0]['topic']}' content",
                    "description": f"This topic averages {tops[0]['avg_views']:,} views ({tops[0]['vs_average']:.1f}x your average)",
                    "expected_impact": f"~{int(tops[0]['avg_views']):,} views per video",
                    "priority_score": topic_opp.get("score", 0),
                    "confidence": min(topic_opp.get("score", 0) * 0.8 + 0.2, 0.95),
                    "evidence": {
                        "topic": tops[0]["topic"],
                        "avg_views": tops[0]["avg_views"],
                        "vs_average": tops[0]["vs_average"],
                        "video_count": tops[0]["video_count"],
                        "supporting_videos": [v for v in top_videos[:2] if v.get("views", 0) >= tops[0].get("avg_views", 0)],
                    },
                    "difficulty": "medium",
                    "time_required": "1-2 hours per video",
                })

        evergreen = scores.get("evergreen", {})
        if isinstance(evergreen, dict) and evergreen.get("score", 0) > 0.4:
            candidates.append({
                "type": "evergreen_opportunity",
                "title": "Update SEO on evergreen content",
                "description": f"Old videos get {evergreen.get('old_vs_recent_ratio', 1):.2f}x recent video average views. Update titles/thumbnails.",
                "expected_impact": "2-3x views on updated videos without new content",
                "priority_score": evergreen.get("score", 0) * 0.8,
                "confidence": min(evergreen.get("score", 0) * 0.7 + 0.2, 0.9),
                "evidence": {
                    "old_vs_recent_ratio": evergreen.get("old_vs_recent_ratio"),
                    "videos_with_ongoing_views": evergreen.get("videos_with_ongoing_views"),
                    "supporting_videos": top_videos[:2],
                },
                "difficulty": "low",
                "time_required": "30 min per video",
            })

        series_opp = scores.get("series_opportunity", {})
        if isinstance(series_opp, dict) and series_opp.get("score", 0) > 0.3:
            candidates = [c for c in candidates if c["type"] != "series_opportunity"]

        momentum = scores.get("momentum", {})
        if isinstance(momentum, dict) and momentum.get("score", 0) > 0.55:
            candidates.append({
                "type": "momentum_opportunity",
                "title": "Increase upload frequency to capitalize on momentum",
                "description": f"Momentum is {momentum['score']:.0%}. Channels increasing uploads by 20% during momentum phases see 40% more views.",
                "expected_impact": "~40% increase in monthly views",
                "priority_score": momentum.get("score", 0) * 0.95,
                "confidence": min(momentum.get("score", 0) * 0.75, 0.85),
                "evidence": {
                    "momentum_pct": momentum.get("momentum_pct"),
                    "short_term_trend": momentum.get("short_term_trend"),
                    "explanation": momentum.get("explanation"),
                },
                "difficulty": "high",
                "time_required": "ongoing",
            })

        candidates.sort(key=lambda x: x["priority_score"], reverse=True)
        return candidates[0] if candidates else None

    @staticmethod
    def _find_top_risk(scores: dict, baseline: dict, trend: dict) -> dict | None:
        candidates = []

        growth_risk = scores.get("growth_risk", {})
        if isinstance(growth_risk, dict) and growth_risk.get("score", 0) > 0.3:
            candidates.append({
                "type": "growth_decline",
                "title": "Views are trending downward",
                "severity": "high" if growth_risk.get("score", 0) > 0.5 else "medium",
                "description": growth_risk.get("explanation", "Viewership is declining"),
                "probability": min(growth_risk.get("score", 0) * 0.9 + 0.1, 0.95),
                "impact": "Reduced reach and revenue",
                "evidence": {
                    "views_trend": growth_risk.get("views_trend"),
                    "variance": growth_risk.get("variance"),
                    "trend_direction": trend.get("trend"),
                    "recent_avg": trend.get("recent_avg"),
                    "older_avg": trend.get("older_avg"),
                },
                "mitigation": "Publish more consistently, experiment with thumbnails",
            })

        burnout_risk = scores.get("burnout_risk", {})
        if isinstance(burnout_risk, dict) and burnout_risk.get("score", 0) > 0.3:
            candidates.append({
                "type": "burnout_risk",
                "title": "Unsustainable publishing rhythm",
                "severity": "high" if burnout_risk.get("score", 0) > 0.5 else "medium",
                "description": burnout_risk.get("explanation", "Upload gaps are increasing"),
                "probability": min(burnout_risk.get("score", 0) * 0.85, 0.9),
                "impact": "Algorithm momentum loss, lower views",
                "evidence": {
                    "avg_gap_days": burnout_risk.get("avg_gap_days"),
                    "gap_trend": burnout_risk.get("gap_trend"),
                },
                "mitigation": "Set a sustainable schedule, batch-record content",
            })

        topic_saturation = scores.get("topic_saturation", {})
        if isinstance(topic_saturation, dict) and topic_saturation.get("score", 0) > 0.3:
            sat_topics = topic_saturation.get("saturated_topics", [])
            if sat_topics:
                candidates.append({
                    "type": "topic_fatigue",
                    "title": f"Topic fatigue: '{sat_topics[0]['topic']}' is losing traction",
                    "severity": "medium",
                    "description": f"{len(sat_topics)} topic(s) showing declining performance. Refreshing your angle could recover views.",
                    "probability": min(topic_saturation.get("score", 0) * 0.8, 0.85),
                    "impact": "CTR drift of 5-15% per repeated topic",
                    "evidence": {
                        "saturated_topics": sat_topics[:3],
                    },
                    "mitigation": "Refresh topic angle, combine with trending formats",
                })

        candidates.sort(key=lambda x: {"high": 3, "medium": 2, "low": 1}.get(x["severity"], 0), reverse=True)
        return candidates[0] if candidates else None

    @staticmethod
    def _find_growth_blocker(scores: dict, baseline: dict, trend: dict) -> dict | None:
        blockers = []

        consistency = scores.get("upload_consistency", {})
        if isinstance(consistency, dict) and consistency.get("score", 0) < 0.4:
            blockers.append({
                "type": "inconsistent_uploads",
                "title": "Irregular upload schedule",
                "impact": "Algorithm prefers predictable creators",
                "details": f"Avg gap: {consistency.get('avg_gap_days', 0):.0f}d, consistency: {consistency.get('gap_consistency', 0):.0%}",
                "severity": "high" if consistency.get("score", 1) < 0.3 else "medium",
            })

        ctr_opp = scores.get("ctr_opportunity", {})
        if isinstance(ctr_opp, dict) and ctr_opp.get("score", 0) > 0.4:
            blockers.append({
                "type": "ctr_gap",
                "title": "Thumbnail and title optimization needed",
                "impact": f"CTR gap of {ctr_opp.get('explanation', '')} between best and worst videos",
                "details": f"Top videos CTR: {ctr_opp.get('avg_high_ctr', 0):.1f}%, Bottom: {ctr_opp.get('avg_low_ctr', 0):.1f}%",
                "severity": "medium",
            })

        retention_opp = scores.get("retention_opportunity", {})
        if isinstance(retention_opp, dict) and retention_opp.get("score", 0) > 0.4:
            blockers.append({
                "type": "duration_optimization",
                "title": f"Video length optimization needed ({retention_opp.get('optimal_duration', 'mixed')})",
                "impact": f"Long videos perform {retention_opp.get('long_avg', 0):,} vs short {retention_opp.get('short_avg', 0):,} avg views",
                "details": retention_opp.get("explanation", ""),
                "severity": "medium",
            })

        if not blockers and baseline.get("total_videos", 0) < 10:
            blockers.append({
                "type": "insufficient_content",
                "title": "Not enough content for reliable analysis",
                "impact": "Need at least 10 videos for meaningful recommendations",
                "details": f"{baseline.get('total_videos', 0)} videos published",
                "severity": "low",
            })

        if not blockers:
            return None

        blockers.sort(key=lambda x: {"high": 3, "medium": 2, "low": 1}.get(x["severity"], 0), reverse=True)
        return blockers[0]

    @staticmethod
    def _get_upload_recommendation(scores: dict, baseline: dict, trend: dict) -> dict | None:
        consistency = scores.get("upload_consistency", {})
        if not isinstance(consistency, dict):
            return None

        current_vpw = consistency.get("videos_per_week", 1.0)

        recommendation = "maintain"
        reasoning = []

        if current_vpw < 1:
            recommendation = "increase"
            reasoning.append(f"You average {current_vpw:.1f} videos/week. Aim for 1/week minimum.")
        elif current_vpw >= 1 and current_vpw < 2:
            recommendation = "increase_to_2"
            reasoning.append(f"At {current_vpw:.1f}/week, increasing to 2/week could accelerate growth.")

        momentum = scores.get("momentum", {})
        if isinstance(momentum, dict) and momentum.get("score", 0) > 0.55:
            recommendation = "accelerate"
            reasoning.append("Momentum is high — this is the best time to increase frequency.")

        burnout_risk = scores.get("burnout_risk", {})
        if isinstance(burnout_risk, dict) and burnout_risk.get("score", 0) > 0.5:
            if recommendation in ("increase", "accelerate"):
                recommendation = "maintain_with_care"
                reasoning.append("Burnout risk is elevated — prioritize sustainability over frequency.")

        best_day = scores.get("publishing_time", {})
        if isinstance(best_day, dict):
            best_day_name = best_day.get("best_day")
            if best_day_name:
                reasoning.append(f"Your best performing upload day is {best_day_name}.")

        return {
            "recommendation": recommendation,
            "current_frequency": f"{current_vpw:.1f} videos/week",
            "reasoning": reasoning,
            "best_upload_day": best_day.get("best_day") if isinstance(best_day, dict) else None,
            "confidence": min(0.5 + current_vpw * 0.1, 0.85),
        }

    @staticmethod
    def _get_content_decay_warning(scores: dict) -> dict | None:
        decay = scores.get("content_decay_rate", {})
        if not isinstance(decay, dict):
            return None

        decay_score = decay.get("score", 0)
        if decay_score < 0.3:
            return None

        return {
            "active": decay_score > 0.4,
            "decay_rate": round(decay_score, 2),
            "severity": "high" if decay_score > 0.6 else "medium" if decay_score > 0.4 else "low",
            "description": decay.get("explanation", "Content is losing daily views faster than average"),
            "young_vpd": decay.get("young_vpd"),
            "old_vpd": decay.get("old_vpd"),
            "advice": "Invest in SEO, create evergreen content, or refresh metadata on top performers",
        }

    @staticmethod
    def _get_best_experiment(scores: dict, experiments: list) -> dict | None:
        experiment_opp = scores.get("experiment_opportunity", {})
        if isinstance(experiment_opp, dict) and experiment_opp.get("score", 0) > 0.3:
            ideas = experiment_opp.get("experiment_ideas", [])
            if ideas:
                return {
                    "type": "try_new_format",
                    "title": ideas[0],
                    "all_ideas": ideas[:3],
                    "expected_impact": "Potential for breakthrough growth if new format resonates",
                    "difficulty": "medium",
                    "priority_score": experiment_opp.get("score", 0),
                    "evidence": {
                        "experiment_ideas": ideas[:3],
                        "reasoning": "Untested formats represent unexplored audience segments",
                    },
                }

        validated = [e for e in experiments if e.get("validation") == "validated"]
        if validated:
            e = validated[0]
            return {
                "type": "scale_validated",
                "title": f"Scale: {e.get('hypothesis', '')[:100]}",
                "all_ideas": [e.get("hypothesis", "")[:100] for e in validated[:3]],
                "expected_impact": "Scaling validated experiments yields 20-40% view improvement",
                "difficulty": "low",
                "priority_score": 0.7,
                "evidence": {
                    "experiment_type": e.get("type"),
                    "learning_summary": e.get("learning_summary"),
                },
            }

        return None

    @staticmethod
    def _get_momentum_assessment(scores: dict) -> dict | None:
        momentum = scores.get("momentum", {})
        if not isinstance(momentum, dict):
            return {"score": 0.5, "direction": "stable", "assessment": "neutral"}

        ms = momentum.get("score", 0.5)
        direction = "accelerating" if ms > 0.55 else "declining" if ms < 0.4 else "stable"

        return {
            "score": round(ms, 3),
            "direction": direction,
            "momentum_pct": momentum.get("momentum_pct"),
            "short_term_trend": momentum.get("short_term_trend"),
            "explanation": momentum.get("explanation", ""),
            "assessment": (
                "Your channel is gaining momentum — act quickly to capitalize"
                if ms > 0.55 else
                "Your channel momentum is stable — maintain current strategy"
                if ms > 0.4 else
                "Your channel is losing momentum — consider strategic changes"
            ),
        }

    @staticmethod
    def _determine_next_action(
        top_opportunity: dict | None,
        top_risk: dict | None,
        growth_blocker: dict | None,
        momentum: dict | None,
    ) -> dict:
        if top_opportunity and momentum and momentum.get("score", 0) > 0.55:
            return {
                "action": top_opportunity["title"],
                "reason": f"This is your highest-ROI action. {top_opportunity.get('description', '')}",
                "expected_outcome": top_opportunity.get("expected_impact", "Improved growth"),
                "confidence": top_opportunity.get("confidence", 0.7),
                "priority": "high",
            }

        if top_risk and top_risk.get("severity") in ("high",):
            return {
                "action": f"Mitigate: {top_risk['title']}",
                "reason": f"Risk is {top_risk.get('probability', 0.5):.0%} probable. {top_risk.get('description', '')}",
                "expected_outcome": "Prevent further decline",
                "confidence": top_risk.get("probability", 0.6),
                "priority": "high",
            }

        if growth_blocker and growth_blocker.get("severity") in ("high", "medium"):
            return {
                "action": f"Remove blocker: {growth_blocker['title']}",
                "reason": f"This is blocking growth. {growth_blocker.get('details', '')}",
                "expected_outcome": "Unlock growth potential",
                "confidence": 0.7,
                "priority": "high" if growth_blocker.get("severity") == "high" else "medium",
            }

        if top_opportunity:
            return {
                "action": top_opportunity["title"],
                "reason": top_opportunity.get("description", ""),
                "expected_outcome": top_opportunity.get("expected_impact", "Improved growth"),
                "confidence": top_opportunity.get("confidence", 0.7),
                "priority": "medium",
            }

        if momentum and momentum.get("direction") == "stable":
            return {
                "action": "Maintain current strategy and monitor",
                "reason": "No urgent risks or opportunities detected. Continue consistent uploads.",
                "expected_outcome": "Sustained current growth trajectory",
                "confidence": 0.8,
                "priority": "low",
            }

        return {
            "action": "Upload more content consistently",
            "reason": "More data enables better recommendations. Aim for at least 1 video/week.",
            "expected_outcome": "Better insights and growth",
            "confidence": 0.9,
            "priority": "high",
        }

    @staticmethod
    def _compute_overall_confidence(baseline: dict) -> float:
        total = baseline.get("total_videos", 0)
        if total < 3:
            return 0.3
        if total < 10:
            return 0.5
        if total < 30:
            return 0.7
        return min(0.85 + (total / 500) * 0.1, 0.95)

    @staticmethod
    def _sanitize_prediction(prediction: Any) -> Any:
        if isinstance(prediction, dict) and "error" in prediction:
            return {"available": False, "reason": prediction.get("message", prediction.get("error", "insufficient data"))}
        return {"available": True, "data": prediction}
