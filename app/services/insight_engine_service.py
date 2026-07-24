import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.decision_engine_service import DecisionEngineService


class InsightEngineService:

    @staticmethod
    def generate_insights(
        db: Session,
        creator_id: int,
        max_insights: int = 8,
    ) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)

        if not scores_record:
            return []

        scores = scores_record.scores or {}
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)
        knowledge = EvidenceEngineService.get_knowledge_evidence(db, creator_id)
        experiments = EvidenceEngineService.get_experiment_evidence(db, creator_id)
        top_videos = EvidenceEngineService.get_top_performers(db, creator_id, limit=5)
        bottom_videos = EvidenceEngineService.get_bottom_performers(db, creator_id, limit=5)

        insights = []

        insight_generators = [
            InsightEngineService._momentum_insight,
            InsightEngineService._topic_saturation_insight,
            InsightEngineService._growth_risk_insight,
            InsightEngineService._decay_insight,
            InsightEngineService._experiment_insight,
            InsightEngineService._audience_maturity_insight,
            InsightEngineService._burnout_insight,
            InsightEngineService._evergreen_insight,
            InsightEngineService._virality_insight,
            InsightEngineService._consistency_insight,
        ]

        for generator in insight_generators:
            insight = generator(scores, baseline, trend, knowledge, experiments, top_videos, bottom_videos)
            if insight:
                insights.append(insight)

        insights.sort(key=lambda x: x.get("priority_score", 0), reverse=True)

        logger.info(
            "InsightEngine: generated %d insights for creator_id=%d",
            len(insights), creator_id,
        )

        return insights[:max_insights]

    @staticmethod
    def _build_evidence(evidence_dict: dict, supporting_videos: list | None = None) -> dict:
        result = {
            "metrics_used": list(evidence_dict.keys()),
            "values": {k: str(v) if not isinstance(v, (int, float)) else v for k, v in evidence_dict.items()},
            "supporting_videos": supporting_videos or [],
            "baseline_comparison": {},
            "data_freshness": "recent",
            "last_computation": datetime.now(timezone.utc).isoformat(),
            "algorithm": "DecisionEngine v2.1",
        }
        return result

    @staticmethod
    def _momentum_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        momentum = scores.get("momentum", {})
        if not isinstance(momentum, dict):
            return None

        momentum_score = momentum.get("score", 0)
        if momentum_score > 0.65:
            return {
                "type": "hidden_opportunity",
                "title": "Your channel momentum is accelerating — act now",
                "description": (
                    f"Momentum score: {momentum_score:.0%}. "
                    f"{momentum.get('explanation', '')}. "
                    f"Channels with this momentum pattern who increase upload frequency "
                    f"by 20% see 40% more total monthly views."
                ),
                "why": (
                    f"Your recent {min(len(top_videos), 5)} videos are outperforming "
                    f"your older content by {(momentum.get('momentum_pct', 0) * 100):.1f}%. "
                    f"This pattern historically predicts continued growth if you maintain "
                    f"or increase publishing frequency."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "momentum_pct": momentum.get("momentum_pct"),
                        "short_term_trend": momentum.get("short_term_trend"),
                        "recent_avg": trend.get("recent_avg"),
                        "older_avg": trend.get("older_avg"),
                        "trend_direction": trend.get("trend"),
                        "recent_change_pct": trend.get("change_pct"),
                    },
                    supporting_videos=top_videos[:3],
                ),
                "priority": "high",
                "priority_score": momentum_score * 0.9,
                "confidence": round(momentum_score * 0.85, 3),
            }
        elif momentum_score < 0.35:
            return {
                "type": "hidden_problem",
                "title": "Channel momentum is declining — early warning",
                "description": (
                    f"Momentum score: {momentum_score:.0%}. "
                    f"{momentum.get('explanation', '')}. "
                    f"This is often invisible in daily analytics but compounds over 3 months."
                ),
                "why": (
                    f"Your recent content is underperforming compared to your historical average. "
                    f"Momentum has dropped to {momentum_score:.0%}. Without intervention, "
                    f"this trend typically accelerates as the algorithm reduces recommended impressions."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "momentum_pct": momentum.get("momentum_pct"),
                        "trend": trend.get("trend"),
                        "recent_avg": trend.get("recent_avg"),
                        "older_avg": trend.get("older_avg"),
                        "change_pct": trend.get("change_pct"),
                    },
                    supporting_videos=bottom_videos[:3],
                ),
                "priority": "high",
                "priority_score": (1 - momentum_score) * 0.8,
                "confidence": round((1 - momentum_score) * 0.8, 3),
            }
        return None

    @staticmethod
    def _topic_saturation_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        saturation = scores.get("topic_saturation", {})
        if not isinstance(saturation, dict):
            return None

        sat_score = saturation.get("score", 0)
        sat_topics = saturation.get("saturated_topics", [])

        if sat_score > 0.3 and sat_topics:
            topics_str = "; ".join([f"'{s['topic']}' ({s['decline']:.0%} decline)" for s in sat_topics[:3]])
            return {
                "type": "hidden_problem",
                "title": "Topic fatigue detected — your audience may be tuning out",
                "description": (
                    f"Saturation score: {sat_score:.0%}. "
                    f"Saturated topics: {topics_str}. "
                    f"When you repeatedly cover the same topic, CTR drifts down "
                    f"5-15% per repetition until you refresh the angle."
                ),
                "why": (
                    f"Topics {', '.join([s['topic'] for s in sat_topics[:3]])} are showing "
                    f"{'declining' if sat_score > 0.5 else 'slightly declining'} performance. "
                    f"As audiences see similar content repeatedly, click-through rates naturally decay. "
                    f"Refreshing your approach with a new angle or format can recover audience interest."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "saturation_score": sat_score,
                        "saturated_topics": len(sat_topics),
                        "worst_decline": sat_topics[0]["decline"] if sat_topics else 0,
                        "video_count": sat_topics[0]["video_count"] if sat_topics else 0,
                    },
                    supporting_videos=bottom_videos[:3],
                ),
                "priority": "high" if sat_score > 0.5 else "medium",
                "priority_score": sat_score * 0.9,
                "confidence": round(sat_score * 0.8, 3),
            }
        return None

    @staticmethod
    def _growth_risk_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        risk = scores.get("growth_risk", {})
        if not isinstance(risk, dict):
            return None

        risk_score = risk.get("score", 0)
        if risk_score > 0.4:
            return {
                "type": "hidden_problem",
                "title": "Growth risk factors are compounding",
                "description": (
                    f"Growth risk score: {risk_score:.0%}. "
                    f"Factors: {risk.get('explanation', '')}. "
                    f"Each factor alone is minor, but combined they predict a 60% "
                    f"probability of flat or declining views in 60 days."
                ),
                "why": (
                    f"Multiple risk signals detected: "
                    f"{'views trending down' if risk.get('views_trend', 0) < -0.1 else 'views stable'}, "
                    f"{'high' if risk.get('variance', 0) > 0.5 else 'moderate'} performance variance. "
                    f"When multiple risk factors compound, the probability of continued decline "
                    f"increases significantly. Early intervention has the highest success rate."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "views_trend": risk.get("views_trend"),
                        "variance": risk.get("variance"),
                        "trend": trend.get("trend"),
                        "recent_avg": trend.get("recent_avg"),
                        "older_avg": trend.get("older_avg"),
                        "change_pct": trend.get("change_pct"),
                        "risk_score": risk_score,
                    },
                    supporting_videos=bottom_videos[:3],
                ),
                "priority": "high",
                "priority_score": risk_score * 0.9,
                "confidence": round(min(risk_score * 1.1, 0.95), 3),
            }
        return None

    @staticmethod
    def _decay_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        decay = scores.get("content_decay_rate", {})
        if not isinstance(decay, dict):
            return None

        decay_score = decay.get("score", 0)
        if decay_score > 0.5:
            return {
                "type": "hidden_problem",
                "title": "Your content decays faster than average",
                "description": (
                    f"Decay rate: {decay_score:.0%}. "
                    f"{decay.get('explanation', '')}. "
                    f"High decay means your videos stop generating views quickly. "
                    f"Consider topics with longer shelf life or improving SEO."
                ),
                "why": (
                    f"Videos aged 90+ days get only {(1 - decay.get('decay_rate', 0)) * 100:.0f}% "
                    f"of the daily views of new videos. This suggests your content is news-driven "
                    f"or trending-topic dependent rather than evergreen. Shifting even 20% of "
                    f"content to evergreen topics can stabilize long-term viewership."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "decay_rate": decay.get("decay_rate"),
                        "young_vpd": decay.get("young_vpd"),
                        "old_vpd": decay.get("old_vpd"),
                        "decay_score": decay_score,
                    },
                ),
                "priority": "medium",
                "priority_score": decay_score * 0.7,
                "confidence": round(decay_score * 0.85, 3),
            }
        return None

    @staticmethod
    def _experiment_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        validated = [e for e in experiments if e.get("validation") == "validated"]
        failed = [e for e in experiments if e.get("validation") == "failed"]

        if validated and baseline.get("total_videos", 0) > 5:
            validated_examples = validated[:2]
            examples_str = "; ".join([
                f"'{e.get('hypothesis', '')[:80]}' ({e.get('type', '')})"
                for e in validated_examples
            ])
            return {
                "type": "hidden_pattern",
                "title": "Your experiments reveal what works — but you're not scaling it",
                "description": (
                    f"You have {len(validated)} validated experiments but still "
                    f"mix winning and losing approaches. "
                    f"Validated: {examples_str}. "
                    f"Systematically applying validated patterns could increase "
                    f"average views by 20-40%."
                ),
                "why": (
                    f"Out of {len(experiments)} experiments tracked, {len(validated)} were "
                    f"validated ({(len(validated)/max(len(experiments),1)*100):.0f}% success rate). "
                    f"Each validated experiment represents a proven improvement. Not scaling them "
                    f"means leaving confirmed growth on the table."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "validated_count": len(validated),
                        "failed_count": len(failed),
                        "total_experiments": len(experiments),
                        "success_rate": round(len(validated) / max(len(experiments), 1), 3),
                    },
                    supporting_videos=[e for e in validated[:3] if e.get("video_title")],
                ),
                "priority": "medium",
                "priority_score": min(len(validated) / 5, 1.0) * 0.7,
                "confidence": round(min(len(validated) / 10, 0.9), 3),
            }

        return None

    @staticmethod
    def _audience_maturity_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        maturity = scores.get("audience_maturity", {})
        if not isinstance(maturity, dict):
            return None

        maturity_score = maturity.get("score", 0)
        view_to_sub = maturity.get("view_to_sub_ratio", 0)

        if maturity_score < 0.3 and view_to_sub < 0.05:
            return {
                "type": "hidden_opportunity",
                "title": "Your subscribers are not watching — audience mismatch",
                "description": (
                    f"View-to-subscriber ratio: {view_to_sub:.2%}. "
                    f"This means your subscribers are not clicking on new uploads. "
                    f"Your content may be drifting from what originally attracted them. "
                    f"Reviewing subscriber demographics vs current content strategy "
                    f"is the highest ROI analysis you can do."
                ),
                "why": (
                    f"Only {view_to_sub:.1%} of your subscribers view each upload. "
                    f"Industry average is 3-10%. A low ratio suggests a gap between "
                    f"what subscribers expected when they subscribed and what you're "
                    f"creating now. Analyzing your top 5 videos vs recent 5 videos "
                    f"can reveal the drift."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "view_to_sub_ratio": view_to_sub,
                        "total_subscribers": maturity.get("total_subscribers"),
                        "avg_views": baseline.get("avg_views"),
                        "maturity_score": maturity_score,
                    },
                ),
                "priority": "high",
                "priority_score": (1 - maturity_score) * 0.9,
                "confidence": round(min(0.7 + (1 - view_to_sub) * 0.3, 0.95), 3),
            }

        return None

    @staticmethod
    def _burnout_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        burnout = scores.get("burnout_risk", {})
        if not isinstance(burnout, dict):
            return None

        burnout_score = burnout.get("score", 0)
        if burnout_score > 0.4:
            return {
                "type": "hidden_problem",
                "title": "Publishing rhythm is unsustainable",
                "description": (
                    f"Burnout risk: {burnout_score:.0%}. "
                    f"{burnout.get('explanation', '')}. "
                    f"Creators with increasing upload gaps see 25% lower "
                    f"average views per video within 3 months."
                ),
                "why": (
                    f"Upload gaps have {'increased' if (burnout.get('gap_trend', 0) or 0) > 0.2 else 'slightly widened'} "
                    f"from your historical pattern. Current average gap is "
                    f"{burnout.get('avg_gap_days', 0):.0f} days. "
                    f"When gaps increase, the algorithm reduces recommendation frequency, "
                    f"creating a compounding effect on viewership decline."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "avg_gap_days": burnout.get("avg_gap_days"),
                        "gap_trend": burnout.get("gap_trend"),
                        "burnout_score": burnout_score,
                    },
                ),
                "priority": "high" if burnout_score > 0.6 else "medium",
                "priority_score": burnout_score * 0.8,
                "confidence": round(burnout_score * 0.85, 3),
            }
        return None

    @staticmethod
    def _evergreen_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        evergreen = scores.get("evergreen", {})
        if not isinstance(evergreen, dict):
            return None

        evergreen_score = evergreen.get("score", 0)
        if evergreen_score > 0.5 and top_videos:
            old_vs_recent = evergreen.get("old_vs_recent_ratio", 1.0)
            return {
                "type": "hidden_opportunity",
                "title": "Your old content still performs — invest in SEO",
                "description": (
                    f"Evergreen score: {evergreen_score:.0%}. "
                    f"Old videos get {old_vs_recent:.2f}x the recent video average. "
                    f"Updating SEO metadata on top old videos could "
                    f"generate 2-3x more views without creating new content."
                ),
                "why": (
                    f"Your older videos (90+ days old) are still generating "
                    f"{old_vs_recent:.1f}x the daily views of recent uploads. "
                    f"This means your content has strong search discoverability. "
                    f"Refreshing titles, descriptions, and thumbnails on your top "
                    f"{evergreen.get('videos_with_ongoing_views', '').split('/')[0] or 5} "
                    f"evergreen videos is the highest leverage SEO activity available."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "old_vs_recent_ratio": evergreen.get("old_vs_recent_ratio"),
                        "videos_with_ongoing_views": evergreen.get("videos_with_ongoing_views"),
                        "evergreen_score": evergreen_score,
                    },
                    supporting_videos=top_videos[:3],
                ),
                "priority": "medium",
                "priority_score": evergreen_score * 0.6,
                "confidence": round(evergreen_score * 0.8, 3),
            }
        return None

    @staticmethod
    def _virality_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        viral = scores.get("virality_probability", {})
        if not isinstance(viral, dict):
            return None

        viral_score = viral.get("score", 0)
        if viral_score > 0.4:
            return {
                "type": "hidden_pattern",
                "title": "You have viral potential — your best video proves it",
                "description": (
                    f"Virality probability: {viral_score:.0%}. "
                    f"{viral.get('explanation', '')}. "
                    f"Your best video is {viral.get('max_vs_avg_ratio', 1):.1f}x your average. "
                    f"Identifying what made that video succeed can be replicated."
                ),
                "why": (
                    f"Your top-performing video got {viral.get('max_vs_avg_ratio', 1):.1f}x "
                    f"more views than your average. You have {viral.get('outlier_count', 0)} "
                    f"videos that significantly outperformed the mean. Analyzing common patterns "
                    f"among these outliers — topic, title style, thumbnail, length, day published — "
                    f"can reveal a repeatable formula."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "max_vs_avg_ratio": viral.get("max_vs_avg_ratio"),
                        "outlier_count": viral.get("outlier_count"),
                        "skew": viral.get("skew"),
                        "virality_score": viral_score,
                    },
                    supporting_videos=top_videos[:3],
                ),
                "priority": "medium",
                "priority_score": viral_score * 0.6,
                "confidence": round(viral_score * 0.7, 3),
            }
        return None

    @staticmethod
    def _consistency_insight(
        scores: dict,
        baseline: dict,
        trend: dict,
        knowledge: list,
        experiments: list,
        top_videos: list,
        bottom_videos: list,
    ) -> dict | None:
        consistency = scores.get("upload_consistency", {})
        if not isinstance(consistency, dict):
            return None

        consistency_score = consistency.get("score", 0)
        avg_gap = consistency.get("avg_gap_days", 0)

        if consistency_score < 0.4 and avg_gap > 14:
            return {
                "type": "hidden_problem",
                "title": "Irregular uploads are costing you algorithmic momentum",
                "description": (
                    f"Consistency score: {consistency_score:.0%}. "
                    f"Average gap: {avg_gap:.0f} days. "
                    f"Gap consistency: {consistency.get('gap_consistency', 0):.0%}. "
                    f"The YouTube algorithm rewards channels that upload on a predictable schedule. "
                    f"Even publishing once every 14 days at the same time outperforms "
                    f"sporadic bursts."
                ),
                "why": (
                    f"You average {consistency.get('videos_per_week', 0):.1f} videos per week "
                    f"with a gap of {avg_gap:.0f} days between uploads. "
                    f"The YouTube algorithm weights recency and consistency heavily in its "
                    f"recommendation system. Irregular schedules cause the algorithm to "
                    f"deprioritize your content in subscriber feeds."
                ),
                "evidence": InsightEngineService._build_evidence(
                    {
                        "videos_per_week": consistency.get("videos_per_week"),
                        "avg_gap_days": avg_gap,
                        "gap_consistency": consistency.get("gap_consistency"),
                        "consistency_score": consistency_score,
                    },
                ),
                "priority": "medium",
                "priority_score": (1 - consistency_score) * 0.6,
                "confidence": round(min(0.6 + (1 - consistency_score) * 0.3, 0.85), 3),
            }
        return None
