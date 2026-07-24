from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.services.insight_engine_service import InsightEngineService
from app.services.decision_engine_service import DecisionEngineService
from app.services.analytics_engine.feature_extraction import (
    FeatureExtractionService,
)


class InsightGenerator:

    @staticmethod
    def generate_insights(
        db: Session,
        user_id: int,
        features: dict,
    ) -> list[dict] | None:
        if not features or features.get("growth_pattern") == "insufficient_data":
            return None

        DecisionEngineService.compute_all_scores(db, user_id)

        computed_insights = InsightEngineService.generate_insights(db, user_id)

        if not computed_insights:
            return InsightGenerator._fallback_insights(features)

        mapped = []
        for ci in computed_insights:
            insight_type = "opportunities"
            if ci.get("type") in ("hidden_problem", "hidden_pattern"):
                insight_type = "growth_problems"
            elif ci.get("type") == "hidden_opportunity":
                insight_type = "opportunities"

            priority = ci.get("priority", "medium")

            evidence = ci.get("evidence", {})
            evidence_str = "; ".join(
                f"{k}={v}" for k, v in evidence.items() if v is not None
            )

            description = ci.get("description", "")
            if evidence_str:
                description = f"{description} | Evidence: {evidence_str}"

            mapped.append({
                "type": insight_type,
                "title": ci.get("title", "Insight"),
                "description": description,
                "priority": priority,
                "confidence": ci.get("confidence", 0.5),
                "source": "deterministic",
                "metadata_json": {
                    "evidence": evidence,
                    "why": ci.get("why", ""),
                    "insight_type": ci.get("type", ""),
                    "priority_score": ci.get("priority_score", 0),
                    "algorithm": "DecisionEngine v2.1",
                    "computed_at": datetime.now(timezone.utc).isoformat(),
                    "sample_size": len(evidence.get("metrics_used", [])) if isinstance(evidence, dict) else 0,
                },
            })

        if mapped:
            logger.info(
                "InsightGenerator: generated %d computed insights for user_id=%d",
                len(mapped), user_id,
            )
            return mapped

        return InsightGenerator._fallback_insights(features)

    @staticmethod
    def _fallback_insights(features: dict) -> list[dict]:
        avg_views = features.get("avg_views", 0)
        best_topics = features.get("best_topics", [])
        worst_topics = features.get("worst_topics", [])
        growth_pattern = features.get("growth_pattern", "")

        insights = []

        if best_topics:
            insights.append({
                "type": "performance",
                "title": f"Strong topics: {', '.join(best_topics[:3])}",
                "description": (
                    f"Your top performing content topics are: "
                    f"{', '.join(best_topics[:3])}. "
                    f"These topics average {avg_views} views."
                ),
                "priority": "high",
                "confidence": 0.80,
                "source": "deterministic",
                "metadata_json": {"topics": best_topics[:3]},
            })

        if worst_topics:
            insights.append({
                "type": "growth_problems",
                "title": f"Weak topics: {', '.join(worst_topics[:3])}",
                "description": (
                    f"Topics that underperform: "
                    f"{', '.join(worst_topics[:3])}. "
                    "Consider reducing frequency or changing angles."
                ),
                "priority": "medium",
                "confidence": 0.70,
                "source": "deterministic",
                "metadata_json": {"weak_topics": worst_topics[:3]},
            })

        if growth_pattern == "accelerating":
            insights.append({
                "type": "performance",
                "title": "Channel momentum is strong",
                "description": (
                    f"Recent videos outperform older ones. "
                    f"Average views: {avg_views}. "
                    f"Capitalize by increasing upload frequency."
                ),
                "priority": "high",
                "confidence": 0.85,
                "source": "deterministic",
                "metadata_json": {"growth_pattern": "accelerating"},
            })
        elif growth_pattern == "declining":
            insights.append({
                "type": "growth_problems",
                "title": "Recent decline detected",
                "description": (
                    f"Recent videos underperform older content. "
                    f"Average views: {avg_views}. "
                    f"Review titles, thumbnails, and topic selection."
                ),
                "priority": "high",
                "confidence": 0.85,
                "source": "deterministic",
                "metadata_json": {"growth_pattern": "declining"},
            })

        return insights
