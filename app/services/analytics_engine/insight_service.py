from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.ai_insight_repository import AIInsightRepository
from app.services.analytics_engine.feature_extraction import (
    FeatureExtractionService,
)
from app.services.ai_engine.insight_generator import InsightGenerator


class InsightService:

    @staticmethod
    def generate_insights(
        db: Session,
        user_id: int,
    ) -> list[dict]:

        features = FeatureExtractionService.extract_features(
            db, user_id
        )

        if features.get("growth_pattern") == "insufficient_data":
            logger.info(
                "Insufficient data for insights: user_id=%d",
                user_id
            )
            return []

        insights = InsightService._try_llm_insights(
            db, user_id, features
        )

        if not insights:
            insights = InsightService._deterministic_insights(
                features
            )

        for insight in insights:
            existing = AIInsightRepository.get_by_user_id_and_type(
                db, user_id, insight["type"]
            )
            is_duplicate = any(
                e.title == insight["title"]
                for e in existing[-20:]
            )
            if is_duplicate:
                continue

            AIInsightRepository.create(
                db,
                user_id=user_id,
                insight_type=insight["type"],
                title=insight["title"],
                description=insight["description"],
                priority=insight["priority"],
                confidence=insight.get("confidence", 0.0),
                source=insight.get("source", "deterministic"),
                metadata_json=insight.get("metadata_json", {}),
            )

        db.commit()

        logger.info(
            "Generated %d insights for user_id=%d (llm=%s)",
            len(insights),
            user_id,
            bool(
                insights
                and insights[0].get("source") == "llm"
                if insights
                else False
            ),
        )

        return insights

    @staticmethod
    def _try_llm_insights(
        db: Session,
        user_id: int,
        features: dict,
    ) -> list[dict] | None:
        return InsightGenerator.generate_insights(
            db, user_id, features
        )

    @staticmethod
    def _deterministic_insights(
        features: dict,
    ) -> list[dict]:
        avg_views = features.get("avg_views", 0)
        best_topics = features.get("best_topics", [])
        best_upload_days = features.get("best_upload_days", [])
        growth_pattern = features.get("growth_pattern", "")

        insights = []

        topic_insights = InsightService._generate_topic_insights(
            avg_views, best_topics
        )
        insights.extend(topic_insights)

        growth_insight = InsightService._generate_growth_insight(
            growth_pattern
        )
        if growth_insight:
            insights.append(growth_insight)

        upload_day_insight = InsightService._generate_upload_day_insight(
            best_upload_days
        )
        if upload_day_insight:
            insights.append(upload_day_insight)

        for insight in insights:
            insight.setdefault("confidence", 0.7)
            insight.setdefault("source", "deterministic")
            insight.setdefault("metadata_json", {})

        return insights

    @staticmethod
    def _generate_topic_insights(
        avg_views: int,
        best_topics: list[str],
    ) -> list[dict]:
        insights = []

        if not best_topics:
            return insights

        if best_topics:
            topics_str = ", ".join(best_topics[:3])
            insights.append({
                "type": "performance",
                "title": f"Strong topics: {', '.join(best_topics[:3])}",
                "description": (
                    f"Your top performing content topics are: {topics_str}. "
                    "These topics consistently drive the most views."
                ),
                "priority": "high",
                "confidence": 0.80,
                "source": "deterministic",
                "metadata_json": {"topics": best_topics[:3]},
            })

        if len(best_topics) >= 2:
            insights.append({
                "type": "performance",
                "title": "Focus on your winning categories",
                "description": (
                    f"Content about '{best_topics[0]}' performs "
                    f"significantly better than your average video. "
                    "Consider creating more content in this area."
                ),
                "priority": "high",
                "confidence": 0.75,
                "source": "deterministic",
                "metadata_json": {"winning_topic": best_topics[0]},
            })

        return insights

    @staticmethod
    def _generate_growth_insight(
        growth_pattern: str,
    ) -> dict | None:
        if growth_pattern == "accelerating":
            return {
                "type": "performance",
                "title": "Your channel is growing",
                "description": (
                    "Your recent videos are outperforming older content. "
                    "This indicates strong channel growth. "
                    "Keep up the momentum with consistent uploads."
                ),
                "priority": "high",
                "confidence": 0.85,
                "source": "deterministic",
                "metadata_json": {"growth_pattern": "accelerating"},
            }
        elif growth_pattern == "declining":
            return {
                "type": "growth_problems",
                "title": "Recent videos underperforming",
                "description": (
                    "Your recent videos are getting fewer views than "
                    "older content. Consider analyzing your titles, "
                    "thumbnails, and topics to reverse this trend."
                ),
                "priority": "high",
                "confidence": 0.85,
                "source": "deterministic",
                "metadata_json": {"growth_pattern": "declining"},
            }
        return None

    @staticmethod
    def _generate_upload_day_insight(
        best_upload_days: list[str],
    ) -> dict | None:
        if not best_upload_days:
            return None

        return {
            "type": "performance",
            "title": f"Best upload day: {best_upload_days[0]}",
            "description": (
                f"Your videos perform best when uploaded on "
                f"{best_upload_days[0]}. "
                "Consider scheduling future uploads on this day."
            ),
            "priority": "medium",
            "confidence": 0.70,
            "source": "deterministic",
            "metadata_json": {"best_day": best_upload_days[0]},
        }