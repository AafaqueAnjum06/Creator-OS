import asyncio
import json

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.recommendation_repository import RecommendationRepository
from app.services.analytics_engine.creator_profile_service import (
    CreatorProfileService,
)
from app.services.analytics_engine.insight_service import InsightService
from app.services.analytics_engine.feature_extraction import (
    FeatureExtractionService,
)
from app.services.ai_engine.llm.factory import get_llm
from app.services.ai_engine.llm.usage_logger import log_llm_usage


class RecommendationService:

    @staticmethod
    def generate_recommendations(
        db: Session,
        user_id: int,
        profile: dict | None = None,
        insights: list[dict] | None = None,
    ) -> list[dict]:

        if profile is None:
            profile = CreatorProfileService.generate_profile(db, user_id)
        if insights is None:
            insights = InsightService.generate_insights(db, user_id)

        if not profile.get("niche"):
            logger.info(
                "No profile data for recommendations: user_id=%d", user_id
            )
            return []

        llm_recommendations = RecommendationService._try_llm_recommendations(
            db, user_id, profile, insights
        )

        if llm_recommendations:
            recommendations = llm_recommendations
        else:
            recommendations = (
                RecommendationService._deterministic_recommendations(
                    profile, insights
                )
            )

        for rec in recommendations:
            RecommendationRepository.create(
                db,
                user_id=user_id,
                recommendation_type=rec["recommendation_type"],
                content=rec["content"],
                confidence=rec["confidence"],
            )

        db.commit()

        logger.info(
            "Generated %d recommendations for user_id=%d (llm=%s)",
            len(recommendations),
            user_id,
            bool(llm_recommendations),
        )

        return recommendations

    @staticmethod
    def _try_llm_recommendations(
        db: Session,
        user_id: int,
        profile: dict,
        insights: list[dict],
    ) -> list[dict] | None:

        try:
            features = FeatureExtractionService.extract_features(
                db, user_id
            )
            channel_ids = FeatureExtractionService._get_channel_ids(
                db, user_id
            )
            rows = FeatureExtractionService._get_videos_with_analytics(
                db, channel_ids
            )

            top_videos = sorted(
                [
                    {
                        "title": r.title,
                        "views": r.views,
                        "likes": r.likes,
                        "comments": r.comments,
                        "duration": r.duration,
                    }
                    for r in rows
                ],
                key=lambda v: v["views"],
                reverse=True,
            )[:5]

            bottom_videos = sorted(
                [
                    {
                        "title": r.title,
                        "views": r.views,
                        "likes": r.likes,
                        "comments": r.comments,
                        "duration": r.duration,
                    }
                    for r in rows
                ],
                key=lambda v: v["views"],
            )[:5]

            llm = get_llm()

            prompt = (
                "You are an expert YouTube creator growth strategist.\n\n"
                "Based on the creator profile, insights, and video data "
                "below, generate 3-5 specific, actionable recommendations.\n\n"
                "CREATOR PROFILE:\n"
                f"{json.dumps(profile, indent=2)}\n\n"
                "INSIGHTS:\n"
                f"{json.dumps(insights, indent=2)}\n\n"
                "TOP 5 VIDEOS (by views):\n"
                f"{json.dumps(top_videos, indent=2)}\n\n"
                "BOTTOM 5 VIDEOS (by views):\n"
                f"{json.dumps(bottom_videos, indent=2)}\n\n"
                "Return ONLY valid JSON with this exact structure, "
                "no other text:\n"
                "{\n"
                '  "recommendations": [\n'
                "    {\n"
                '      "title": "Short headline for the recommendation",\n'
                '      "reason": "Why this works for this creator based on their data (reference specific videos, topics, or metrics)",\n'
                '      "action": "Specific, actionable step they should take",\n'
                '      "confidence": 0.0\n'
                "    }\n"
                "  ]\n"
                "}\n\n"
                "RULES:\n"
                "- Be specific and data-driven, not generic\n"
                "- Each recommendation must reference actual creator data\n"
                "- Compare what works vs what doesn't\n"
                "- Confidence must be between 0.0 and 1.0\n"
                "- Avoid vague advice like 'make better videos'\n"
                '- Good: "Create more AI automation workflow tutorials because those videos generate 2.5x higher views than your average"\n'
                '- Bad: "Make more videos about popular topics"'
            )

            result = asyncio.run(llm.generate(prompt))

            log_llm_usage(
                db,
                user_id=user_id,
                result=result,
                task_type="recommendation_generation",
                success=True,
            )
            db.flush()

            raw = result.content
            raw = raw.removeprefix("```json").removesuffix("```").strip()

            if not raw:
                logger.warning("LLM returned empty response")
                return None

            parsed = json.loads(raw)

            recommendations_list = parsed.get("recommendations", parsed)
            if isinstance(recommendations_list, dict):
                recommendations_list = [recommendations_list]

            if (
                not isinstance(recommendations_list, list)
                or len(recommendations_list) == 0
            ):
                logger.warning("LLM returned empty recommendations list")
                return None

            normalized = []
            for rec in recommendations_list:
                if "title" in rec and "reason" in rec and "action" in rec:
                    normalized.append(
                        {
                            "recommendation_type": "ai_generated",
                            "content": (
                                f"{rec['title']}: {rec['reason']} "
                                f"{rec['action']}"
                            ),
                            "confidence": float(
                                rec.get("confidence", 0.5)
                            ),
                        }
                    )
                elif "recommendation_type" in rec and "content" in rec:
                    normalized.append(
                        {
                            "recommendation_type": rec["recommendation_type"],
                            "content": rec["content"],
                            "confidence": float(
                                rec.get("confidence", 0.5)
                            ),
                        }
                    )

            if not normalized:
                logger.warning("LLM returned unrecognized format")
                return None

            return normalized

        except ValueError as e:
            logger.warning(
                "LLM provider error, using fallback: %s", str(e)
            )
            log_llm_usage(
                db,
                user_id=user_id,
                task_type="recommendation_generation",
                success=False,
                error=str(e),
            )
            db.flush()
            return None
        except Exception as e:
            logger.warning(
                "LLM recommendation failed, using fallback: %s", str(e)
            )
            log_llm_usage(
                db,
                user_id=user_id,
                task_type="recommendation_generation",
                success=False,
                error=str(e),
            )
            db.flush()
            return None

    @staticmethod
    def _deterministic_recommendations(
        profile: dict,
        insights: list[dict],
    ) -> list[dict]:
        recommendations = []
        best_content = profile.get("best_content", [])
        growth_pattern = profile.get("growth_pattern", "")
        niche = profile.get("niche", "content")
        best_upload_day = profile.get("best_upload_day")

        if best_content:
            topics = ", ".join(best_content[:3])
            recommendations.append(
                {
                    "recommendation_type": "content",
                    "content": (
                        f"Create more content about {topics}. "
                        "These topics drive your highest engagement."
                    ),
                    "confidence": 0.85,
                }
            )

            if len(best_content) >= 1:
                recommendations.append(
                    {
                        "recommendation_type": "topic",
                        "content": (
                            f"Double down on '{best_content[0]}' content. "
                            "Create a series or playlist to maximize reach."
                        ),
                        "confidence": 0.75,
                    }
                )

        if best_upload_day:
            recommendations.append(
                {
                    "recommendation_type": "upload",
                    "content": (
                        f"Upload your videos on {best_upload_day}. "
                        "This is when your audience is most engaged."
                    ),
                    "confidence": 0.70,
                }
            )

        for insight in insights:
            if "declining" in insight.get("title", "").lower() or "underperforming" in insight.get("title", "").lower():
                recommendations.append(
                    {
                        "recommendation_type": "optimization",
                        "content": (
                            "Analyze your last 5 videos' titles, thumbnails, "
                            "and first 30 seconds. Consider testing new topics "
                            "or formats to reverse the decline."
                        ),
                        "confidence": 0.80,
                    }
                )
                break

        if growth_pattern == "accelerating":
            recommendations.append(
                {
                    "recommendation_type": "optimization",
                    "content": (
                        "Your channel momentum is strong. Increase upload "
                        "frequency to capitalize on growth."
                    ),
                    "confidence": 0.65,
                }
            )

        recommendations.append(
            {
                "recommendation_type": "optimization",
                "content": (
                    f"Focus on creating {niche} content that provides "
                    "unique value to your audience. Consistency and "
                    "quality are key to sustained growth."
                ),
                "confidence": 0.60,
            }
        )

        return recommendations[:5]
