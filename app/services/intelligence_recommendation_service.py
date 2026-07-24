from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_recommendation import CreatorRecommendation
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_recommendation_repository import CreatorRecommendationRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.decision_engine_service import DecisionEngineService
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.creator_experiment_service import CreatorExperimentService


class IntelligenceRecommendationService:

    @staticmethod
    def generate_structured_recommendations(
        db: Session,
        creator_id: int,
        max_recommendations: int = 5,
    ) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)

        if not scores_record:
            return []

        scores = scores_record.scores or {}
        knowledge = CreatorKnowledgeRepository.get_active_knowledge(db, creator_id, min_confidence=0.4, limit=50)
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)

        candidates = []

        candidates.extend(
            IntelligenceRecommendationService._topic_opportunity_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._content_gap_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._format_experiment_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._publishing_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._duration_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._knowledge_recs(db, creator_id, knowledge, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._growth_risk_recs(db, creator_id, scores, baseline)
        )
        candidates.extend(
            IntelligenceRecommendationService._momentum_recs(db, creator_id, scores, baseline)
        )

        candidates.sort(key=lambda x: x["priority_score"], reverse=True)

        top_candidates = candidates[:max_recommendations]

        created = []
        for cand in top_candidates:
            rec = CreatorRecommendationRepository.create(
                db,
                creator_id=creator_id,
                recommendation_type=cand["recommendation_type"],
                title=cand["title"],
                description=cand["description"],
                reasoning=cand["reasoning"],
                expected_outcome=cand["expected_outcome"],
                confidence_score=cand["confidence_score"],
            )
            created.append(rec)

        if created:
            logger.info(
                "IntelligenceRecommendation: generated %d structured recs for creator_id=%d",
                len(created), creator_id,
            )

        return created

    @staticmethod
    def _topic_opportunity_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        topic_opp = scores.get("topic_opportunity", {})
        if not isinstance(topic_opp, dict):
            return recs

        opportunities = topic_opp.get("top_opportunities", [])
        for opp in opportunities[:2]:
            topic = opp.get("topic", "")
            score = opp.get("score", 0)
            if score < 0.4:
                continue

            vs_avg = opp.get("vs_average", 1.0)
            evidence = EvidenceEngineService.get_evidence_for_topic(db, creator_id, topic, limit=3)
            evidence_titles = [e["title"] for e in evidence if e.get("title")]

            description_parts = [
                f"Create more '{topic}' content — it performs {vs_avg:.1f}x your channel average.",
            ]
            if evidence_titles:
                description_parts.append(f"Supporting videos: {', '.join(evidence_titles[:2])}")

            recs.append({
                "recommendation_type": "topic_suggestion",
                "title": f"Capitalize on '{topic}' topic strength",
                "description": " | ".join(description_parts),
                "reasoning": (
                    f"Topic '{topic}' averages {opp.get('avg_views', 0)} views "
                    f"({vs_avg:.1f}x channel average of {baseline.get('avg_views', 0)}). "
                    f"Confidence: {score:.0%}. "
                    f"Video count: {opp.get('video_count', 0)}."
                ),
                "expected_outcome": {
                    "estimated_views": int(baseline.get("avg_views", 0) * vs_avg),
                    "vs_channel_average": vs_avg,
                    "confidence": score,
                    "impact_level": "high" if score > 0.7 else "moderate",
                },
                "confidence_score": score,
                "priority_score": score * 1.0,
            })

        return recs

    @staticmethod
    def _content_gap_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        gap = scores.get("content_gap", {})
        if not isinstance(gap, dict):
            return recs

        gap_score = gap.get("score", 0)
        missing = (gap.get("gaps", {}) or {}).get("missing_formats", [])

        if gap_score > 0.3 and missing:
            for fmt in missing[:2]:
                evidence = EvidenceEngineService.get_evidence_for_format(db, creator_id, fmt, limit=3)
                fmt_score = min(gap_score + 0.1, 1.0)

                recs.append({
                    "recommendation_type": "content_strategy",
                    "title": f"Test '{fmt}' content format",
                    "description": (
                        f"You haven't tried '{fmt}' format yet. "
                        f"This is an untapped content opportunity."
                    ),
                    "reasoning": (
                        f"Content gap analysis shows '{fmt}' is untried. "
                        f"Existing formats cover {len(missing)} missing formats. "
                        f"Experimenting with new formats reduces saturation risk."
                    ),
                    "expected_outcome": {
                        "estimated_views": int(baseline.get("avg_views", 0) * 0.8),
                        "risk_level": "medium",
                        "novelty_bonus": "high",
                        "impact_level": "moderate",
                    },
                    "confidence_score": round(fmt_score, 3),
                    "priority_score": fmt_score * 0.8,
                })

        return recs

    @staticmethod
    def _format_experiment_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        experiment_opp = scores.get("experiment_opportunity", {})
        if not isinstance(experiment_opp, dict):
            return recs

        score = experiment_opp.get("score", 0)
        ideas = experiment_opp.get("experiment_ideas", [])

        if score > 0.3 and ideas:
            for idea in ideas[:1]:
                recs.append({
                    "recommendation_type": "content_strategy",
                    "title": f"Experiment: {idea}",
                    "description": f"Design a test: {idea}. Run for 3-5 videos to gather signal.",
                    "reasoning": (
                        f"Experiment opportunity score: {score:.0%}. "
                        f"Testing new approaches prevents stagnation and reveals "
                        f"untapped growth channels."
                    ),
                    "expected_outcome": {
                        "estimated_views": int(baseline.get("avg_views", 0) * 0.7),
                        "test_duration": "3-5 videos",
                        "success_criteria": "20% improvement over current average",
                        "impact_level": "exploratory",
                    },
                    "confidence_score": round(score * 0.7, 3),
                    "priority_score": score * 0.6,
                })

        return recs

    @staticmethod
    def _publishing_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        pub = scores.get("publishing_time", {})
        if not isinstance(pub, dict):
            return recs

        best_day = pub.get("best_day")
        score = pub.get("score", 0)

        if best_day and score > 0.4:
            day_perf = pub.get("day_performance", {})
            current_avg = baseline.get("avg_views", 0)

            recs.append({
                "recommendation_type": "content_strategy",
                "title": f"Upload on {best_day} for optimal performance",
                "description": (
                    f"Your {best_day} videos average {day_perf.get(best_day, 0)} views "
                    f"vs {current_avg} channel average."
                ),
                "reasoning": (
                    f"Publishing analysis shows {best_day} outperforms other days. "
                    f"Score: {score:.0%}. "
                    f"Schedule uploads for {best_day} to maximize initial visibility."
                ),
                "expected_outcome": {
                    "estimated_views": int(day_perf.get(best_day, current_avg)),
                    "improvement_vs_average": round(day_perf.get(best_day, current_avg) / max(current_avg, 1), 2),
                    "impact_level": "moderate",
                },
                "confidence_score": round(score, 3),
                "priority_score": score * 0.7,
            })

        return recs

    @staticmethod
    def _duration_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        retention = scores.get("retention_opportunity", {})
        if not isinstance(retention, dict):
            return recs

        score = retention.get("score", 0)
        optimal = retention.get("optimal_duration")

        if score > 0.3 and optimal:
            long_avg = retention.get("long_avg", 0)
            short_avg = retention.get("short_avg", 0)
            ratio = long_avg / max(short_avg, 1)

            if optimal == "long" and ratio > 1.2:
                recs.append({
                    "recommendation_type": "content_strategy",
                    "title": "Shift to longer-form content",
                    "description": (
                        f"Videos 8+ min average {long_avg} views vs {short_avg} for shorter. "
                        f"That's {ratio:.1f}x better performance."
                    ),
                    "reasoning": (
                        f"Retention analysis shows long-form outperforms short-form "
                        f"by {ratio:.1f}x. Score: {score:.0%}. "
                        f"Longer content also enables mid-roll ads."
                    ),
                    "expected_outcome": {
                        "estimated_views": int(long_avg),
                        "improvement_vs_short": ratio,
                        "enable_midroll_ads": True,
                        "impact_level": "high",
                    },
                    "confidence_score": round(score, 3),
                    "priority_score": score * 0.9,
                })
            elif optimal == "short" and ratio < 0.8:
                recs.append({
                    "recommendation_type": "content_strategy",
                    "title": "Optimize for shorter content",
                    "description": (
                        f"Shorter videos average {short_avg} views vs {long_avg} for long-form. "
                        f"That's {1/ratio:.1f}x better performance."
                    ),
                    "reasoning": (
                        f"Duration analysis shows shorter content resonates more. "
                        f"Score: {score:.0%}. Focus on concise, high-density content."
                    ),
                    "expected_outcome": {
                        "estimated_views": int(short_avg),
                        "impact_level": "moderate",
                    },
                    "confidence_score": round(score, 3),
                    "priority_score": score * 0.8,
                })

        return recs

    @staticmethod
    def _knowledge_recs(
        db: Session,
        creator_id: int,
        knowledge: list,
        baseline: dict,
    ) -> list[dict]:
        recs = []

        for node in knowledge:
            if node.knowledge_type not in ("winning_pattern", "content_strategy"):
                continue
            if node.confidence_score < 0.6:
                continue
            if node.impact_score < 0.3:
                continue

            supporting = []
            for vid in (node.supporting_video_ids or [])[:3]:
                from sqlalchemy.orm import Session
                from app.models.video import Video
                from app.models.video_analytics import VideoAnalytics
                video = db.query(Video).filter(Video.id == vid).first()
                analytics = db.query(VideoAnalytics).filter(VideoAnalytics.video_id == vid).first()
                if video:
                    supporting.append(f"'{video.title}' ({analytics.views if analytics else 0} views)")

            evidence_str = "; ".join(supporting) if supporting else f"{node.evidence_count} videos"
            impact = node.impact_score

            recs.append({
                "recommendation_type": "winning_pattern",
                "title": f"Doubledown: {node.claim}",
                "description": (
                    f"This pattern has {node.evidence_count} supporting videos "
                    f"with {impact:.0%} impact score. "
                    f"Evidence: {evidence_str}"
                ),
                "reasoning": (
                    f"Knowledge graph pattern: {node.knowledge_type}. "
                    f"Confidence: {node.confidence_score:.0%}. "
                    f"This is a statistically validated winning strategy."
                ),
                "expected_outcome": {
                    "estimated_views": int(baseline.get("avg_views", 0) * (1 + impact)),
                    "improvement_vs_average": 1 + impact,
                    "confidence": node.confidence_score,
                    "impact_level": "high" if impact > 0.5 else "moderate",
                },
                "confidence_score": node.confidence_score,
                "priority_score": node.confidence_score * 0.9 + impact * 0.1,
            })

        return recs

    @staticmethod
    def _growth_risk_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        risk = scores.get("growth_risk", {})
        if not isinstance(risk, dict):
            return recs

        risk_score = risk.get("score", 0)
        if risk_score > 0.4:
            recs.append({
                "recommendation_type": "content_strategy",
                "title": "Address growth risk factors",
                "description": risk.get("explanation", "Growth risk detected"),
                "reasoning": (
                    f"Risk score: {risk_score:.0%}. "
                    f"Views trend: {risk.get('views_trend', 0):.0%}. "
                    f"Variance: {risk.get('variance', 0):.2f}. "
                    f"These indicators suggest channel trajectory needs attention."
                ),
                "expected_outcome": {
                    "risk_reduction": "Stabilize growth trajectory",
                    "time_horizon": "4-8 weeks",
                    "impact_level": "high",
                },
                "confidence_score": round(risk_score, 3),
                "priority_score": risk_score * 0.9,
            })

        return recs

    @staticmethod
    def _momentum_recs(
        db: Session,
        creator_id: int,
        scores: dict,
        baseline: dict,
    ) -> list[dict]:
        recs = []
        momentum = scores.get("momentum", {})
        if not isinstance(momentum, dict):
            return recs

        momentum_score = momentum.get("score", 0)
        if momentum_score > 0.7:
            recs.append({
                "recommendation_type": "content_strategy",
                "title": "Capitalize on channel momentum",
                "description": (
                    f"Channel momentum score: {momentum_score:.0%}. "
                    f"Recent videos are outperforming older ones significantly."
                ),
                "reasoning": (
                    f"Momentum analysis: {momentum.get('explanation', '')}. "
                    f"Momentum indicator: {momentum.get('momentum_pct', 0):.0%}. "
                    f"Increase upload frequency or double down on winning topics."
                ),
                "expected_outcome": {
                    "strategy": "Increase frequency + double down on winning topics",
                    "time_horizon": "2-4 weeks",
                    "impact_level": "high",
                },
                "confidence_score": round(momentum_score, 3),
                "priority_score": momentum_score * 0.8,
            })

        return recs
