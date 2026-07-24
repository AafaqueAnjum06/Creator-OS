from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.recommendation import Recommendation
from app.repositories.recommendation_repository import RecommendationRepository
from app.services.analytics_engine.creator_profile_service import (
    CreatorProfileService,
)
from app.services.analytics_engine.insight_service import InsightService
from app.services.intelligence_recommendation_service import IntelligenceRecommendationService
from app.services.decision_engine_service import DecisionEngineService


class RecommendationService:

    @staticmethod
    def generate_recommendations(
        db: Session,
        user_id: int,
        profile: dict | None = None,
        insights: list[dict] | None = None,
    ) -> list[dict]:

        DecisionEngineService.compute_all_scores(db, user_id)

        structured_recs = IntelligenceRecommendationService.generate_structured_recommendations(
            db, user_id, max_recommendations=5,
        )

        created = []
        for rec in structured_recs:
            content = rec.title
            if rec.description:
                content = f"{rec.title}: {rec.description}"
            if rec.reasoning:
                content = f"{content} | {rec.reasoning}"

            content_hash = Recommendation.compute_hash(
                rec.recommendation_type, content
            )
            existing = RecommendationRepository.get_by_user_and_hash(
                db, user_id, content_hash
            )
            if existing:
                continue

            RecommendationRepository.create(
                db,
                user_id=user_id,
                recommendation_type=rec.recommendation_type,
                content=content,
                content_hash=content_hash,
                confidence=rec.confidence_score,
            )
            created.append({
                "recommendation_type": rec.recommendation_type,
                "content": content,
                "confidence": rec.confidence_score,
            })

        if created:
            logger.info(
                "Generated %d computed recommendations for user_id=%d",
                len(created), user_id,
            )

        return created
