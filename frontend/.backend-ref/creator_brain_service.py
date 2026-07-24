from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.creator_features_repository import (
    CreatorFeaturesRepository,
)
from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.creator_analysis_run_repository import (
    CreatorAnalysisRunRepository,
)
from app.services.analytics_engine.creator_profile_service import (
    CreatorProfileService,
)
from app.tasks.creator_analysis_task import CreatorAnalysisTask


def _serialize_insight(i):
    return {
        "id": i.id,
        "type": i.type,
        "title": i.title,
        "description": i.description,
        "priority": i.priority,
        "confidence": i.confidence,
        "source": i.source,
        "metadata_json": i.metadata_json,
        "created_at": i.created_at,
    }


def _serialize_recommendation(r):
    return {
        "id": r.id,
        "recommendation_type": r.recommendation_type,
        "content": r.content,
        "confidence": r.confidence,
        "created_at": r.created_at,
    }


class CreatorBrainService:

    @staticmethod
    def get_profile(
        db: Session,
        user_id: int,
    ) -> dict:
        features = CreatorFeaturesRepository.get_by_user_id(
            db, user_id
        )

        if features:
            return {
                "profile": {
                    "niche": features.niche,
                    "creator_type": features.content_style,
                    "best_content": features.best_topics,
                    "worst_content": features.worst_topics,
                    "best_duration": CreatorProfileService._format_duration(
                        features.avg_video_duration
                    ),
                    "best_upload_day": (
                        features.best_upload_days[0]
                        if features.best_upload_days
                        else None
                    ),
                    "growth_pattern": features.growth_pattern,
                    "audience_behavior": features.audience_behavior,
                    "avg_views": features.avg_views,
                    "median_views": features.median_views,
                    "avg_ctr": features.avg_ctr,
                },
                "features": {
                    "niche": features.niche,
                    "avg_views": features.avg_views,
                    "median_views": features.median_views,
                    "avg_ctr": features.avg_ctr,
                    "avg_retention": features.avg_retention,
                    "avg_video_duration": features.avg_video_duration,
                    "best_topics": features.best_topics,
                    "worst_topics": features.worst_topics,
                    "best_upload_days": features.best_upload_days,
                    "best_upload_time": features.best_upload_time,
                    "content_style": features.content_style,
                    "growth_pattern": features.growth_pattern,
                    "audience_behavior": features.audience_behavior,
                    "updated_at": features.updated_at,
                },
            }

        profile = CreatorProfileService.generate_profile(
            db, user_id
        )

        return {
            "profile": profile,
            "features": None,
        }

    @staticmethod
    def get_insights(
        db: Session,
        user_id: int,
    ) -> list[dict]:
        insights = AIInsightRepository.get_latest_batch(
            db, user_id
        )

        return [_serialize_insight(i) for i in insights]

    @staticmethod
    def get_recommendations(
        db: Session,
        user_id: int,
    ) -> list[dict]:
        recommendations = RecommendationRepository.get_latest_batch(
            db, user_id
        )

        return [_serialize_recommendation(r) for r in recommendations]

    @staticmethod
    def get_analysis_history(
        db: Session,
        user_id: int,
    ) -> dict:

        raw_insight_batches = AIInsightRepository.get_batches(
            db,
            user_id
        )

        raw_rec_batches = RecommendationRepository.get_batches(
            db,
            user_id
        )

        runs = CreatorAnalysisRunRepository.get_by_user_id(
            db,
            user_id
        )


        insight_batches = [
            {
                "batch_timestamp": batch["created_at"],
                "count": batch["insight_count"],
            }
            for batch in raw_insight_batches
        ]


        rec_batches = [
            {
                "batch_timestamp": batch["created_at"],
                "count": batch["rec_count"],
            }
            for batch in raw_rec_batches
        ]


        return {
            "insight_batches": insight_batches,

            "rec_batches": rec_batches,

            "runs": [
                {
                    "id": r.id,
                    "provider": r.provider,
                    "model": r.model,
                    "analysis_type": r.analysis_type,
                    "videos_analyzed": r.videos_analyzed,
                    "insights_count": r.insights_count,
                    "recommendations_count": r.recommendations_count,
                    "summary": r.summary,
                    "created_at": r.created_at,
                }
                for r in runs
            ],
        }

    @staticmethod
    def run_analysis(
        db: Session,
        user_id: int,
    ) -> dict:
        return CreatorAnalysisTask.run_for_user(
            db, user_id
        )
