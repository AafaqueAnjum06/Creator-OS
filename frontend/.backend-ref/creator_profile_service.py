from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.creator_features_repository import (
    CreatorFeaturesRepository
)
from app.services.analytics_engine.feature_extraction import (
    FeatureExtractionService
)


class CreatorProfileService:

    @staticmethod
    def _determine_creator_type(
        niche: str | None,
        best_topics: list[str],
        audience_behavior: dict,
    ) -> str:
        if not niche or niche == "General Content Creator":
            return "General Creator"

        niche_lower = niche.lower()

        if "education" in niche_lower or "tutorial" in niche_lower:
            return "Educational Creator"
        elif "entertainment" in niche_lower:
            return "Entertainment Creator"
        elif "gaming" in niche_lower:
            return "Gaming Creator"
        elif "tech" in niche_lower or "coding" in niche_lower:
            return "Tech Creator"
        elif "music" in niche_lower:
            return "Music Creator"
        elif "travel" in niche_lower:
            return "Travel Creator"
        elif "fitness" in niche_lower or "health" in niche_lower:
            return "Health & Fitness Creator"
        elif "ai" in niche_lower:
            return "AI & Innovation Creator"
        elif "automation" in " ".join(best_topics).lower():
            return "Automation & Productivity Creator"
        elif "business" in niche_lower or "money" in niche_lower or "finance" in niche_lower:
            return "Business & Finance Creator"

        return "Educational Creator"

    @staticmethod
    def _format_duration(seconds: int) -> str:
        if seconds <= 0:
            return "N/A"

        minutes = seconds // 60

        if minutes < 3:
            return "Under 3 minutes"
        elif minutes < 5:
            return "3-5 minutes"
        elif minutes < 8:
            return "5-8 minutes"
        elif minutes < 12:
            return "8-12 minutes"
        elif minutes < 20:
            return "12-20 minutes"
        elif minutes < 30:
            return "20-30 minutes"
        elif minutes < 60:
            return "30-60 minutes"
        else:
            return "Over 60 minutes"

    @staticmethod
    def generate_profile(
        db: Session,
        user_id: int,
    ) -> dict:

        features = FeatureExtractionService.extract_features(
            db, user_id
        )

        if not features.get("best_topics") and not features.get("niche"):
            return {
                "niche": None,
                "creator_type": None,
                "best_content": [],
                "worst_content": [],
                "best_duration": "N/A",
                "best_upload_day": None,
                "growth_pattern": "insufficient_data",
                "audience_behavior": {},
            }

        creator_type = CreatorProfileService._determine_creator_type(
            niche=features.get("niche"),
            best_topics=features.get("best_topics", []),
            audience_behavior=features.get("audience_behavior", {}),
        )

        profile = {
            "niche": features.get("niche") or creator_type,
            "creator_type": creator_type,
            "best_content": features.get("best_topics", []),
            "worst_content": features.get("worst_topics", []),
            "best_duration": CreatorProfileService._format_duration(
                features.get("avg_video_duration", 0)
            ),
            "best_upload_day": (
                features["best_upload_days"][0]
                if features.get("best_upload_days")
                else None
            ),
            "growth_pattern": features.get("growth_pattern", "insufficient_data"),
            "audience_behavior": features.get("audience_behavior", {}),
            "avg_views": features.get("avg_views", 0),
            "median_views": features.get("median_views", 0),
            "avg_ctr": features.get("avg_ctr", 0.0),
        }

        CreatorFeaturesRepository.upsert(
            db,
            user_id=user_id,
            niche=profile["niche"],
            avg_views=features.get("avg_views", 0),
            median_views=features.get("median_views", 0),
            avg_ctr=features.get("avg_ctr", 0.0),
            avg_retention=features.get("avg_retention", 0.0),
            avg_video_duration=features.get("avg_video_duration", 0),
            best_topics=features.get("best_topics", []),
            worst_topics=features.get("worst_topics", []),
            best_upload_days=features.get("best_upload_days", []),
            best_upload_time=features.get("best_upload_time"),
            content_style=features.get("content_style"),
            growth_pattern=features.get("growth_pattern"),
            audience_behavior=features.get("audience_behavior", {}),
        )

        db.commit()

        logger.info(
            "Creator profile generated for user_id=%d: niche=%s, type=%s",
            user_id, profile["niche"], creator_type,
        )

        return profile
