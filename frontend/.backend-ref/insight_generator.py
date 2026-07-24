import asyncio
import json
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.services.ai_engine.llm.factory import get_llm
from app.services.ai_engine.llm.usage_logger import log_llm_usage
from app.services.analytics_engine.feature_extraction import (
    FeatureExtractionService,
)


DURATION_BUCKET_LABELS = {
    "under_3min": "Under 3 minutes",
    "3_5min": "3-5 minutes",
    "5_8min": "5-8 minutes",
    "8_12min": "8-12 minutes",
    "12_20min": "12-20 minutes",
    "20_30min": "20-30 minutes",
    "over_30min": "Over 30 minutes",
}


def _get_video_data(rows) -> list[dict]:
    videos = []
    for r in rows:
        videos.append({
            "title": r.title,
            "views": r.views,
            "likes": r.likes,
            "comments": r.comments,
            "duration": r.duration,
            "published_at": (
                r.published_at.isoformat()
                if r.published_at
                else None
            ),
        })
    return videos


class InsightGenerator:

    @staticmethod
    def generate_insights(
        db: Session,
        user_id: int,
        features: dict,
    ) -> list[dict] | None:

        channel_ids = FeatureExtractionService._get_channel_ids(db, user_id)
        rows = FeatureExtractionService._get_videos_with_analytics(
            db, channel_ids
        )

        if not rows:
            return None

        profile = InsightGenerator._build_profile(features)
        metrics = InsightGenerator._build_metrics(features)
        videos = _get_video_data(rows)

        try:
            llm = get_llm()
            prompt = InsightGenerator._build_prompt(
                profile, metrics, videos
            )
            result = asyncio.run(llm.generate(prompt))

            log_llm_usage(
                db,
                user_id=user_id,
                result=result,
                task_type="insight_generation",
                success=True,
            )
            db.flush()

            raw = result.content
            raw = raw.removeprefix("```json").removesuffix("```").strip()

            if not raw:
                logger.warning("InsightGenerator: LLM returned empty response")
                return None

            parsed = json.loads(raw)
            insights = parsed.get("insights", parsed)
            if isinstance(insights, dict):
                insights = [insights]

            if not isinstance(insights, list) or len(insights) == 0:
                logger.warning("InsightGenerator: LLM returned empty list")
                return None

            validated = InsightGenerator._validate_insights(insights)
            if validated:
                logger.info(
                    "InsightGenerator: generated %d insights via LLM",
                    len(validated)
                )
                return validated

            return None

        except ValueError as e:
            logger.warning(
                "InsightGenerator: LLM provider error: %s", str(e)
            )
            log_llm_usage(
                db,
                user_id=user_id,
                task_type="insight_generation",
                success=False,
                error=str(e),
            )
            db.flush()
            return None
        except Exception as e:
            logger.warning(
                "InsightGenerator: failed: %s", str(e)
            )
            log_llm_usage(
                db,
                user_id=user_id,
                task_type="insight_generation",
                success=False,
                error=str(e),
            )
            db.flush()
            return None

    @staticmethod
    def _build_profile(features: dict) -> dict:
        bucket = features.get("best_duration_bucket")
        duration_label = DURATION_BUCKET_LABELS.get(bucket, "Unknown")

        return {
            "niche": features.get("niche", "unknown"),
            "creator_type": features.get("content_style", "unknown"),
            "best_topics": features.get("best_topics", [])[:3],
            "worst_topics": features.get("worst_topics", [])[:3],
            "best_duration": duration_label,
            "best_upload_days": features.get("best_upload_days", [])[:2],
            "growth_pattern": features.get("growth_pattern", "unknown"),
        }

    @staticmethod
    def _build_metrics(features: dict) -> dict:
        dur_perf = features.get("duration_performance", {})
        duration_insights = {}
        for bucket, data in dur_perf.items():
            label = DURATION_BUCKET_LABELS.get(bucket, bucket)
            if data["count"] > 0:
                avg = int(data["views"] / data["count"])
                duration_insights[label] = {
                    "avg_views": avg,
                    "video_count": data["count"],
                }

        return {
            "avg_views": features.get("avg_views", 0),
            "median_views": features.get("median_views", 0),
            "avg_ctr": features.get("avg_ctr", 0.0),
            "total_videos": features.get("audience_behavior", {}).get(
                "total_videos_analyzed", 0
            ),
            "avg_likes_per_video": features.get("audience_behavior", {}).get(
                "avg_likes_per_video", 0
            ),
            "avg_comments_per_video": features.get("audience_behavior", {}).get(
                "avg_comments_per_video", 0
            ),
            "duration_performance": duration_insights,
        }

    @staticmethod
    def _build_prompt(
        profile: dict,
        metrics: dict,
        videos: list[dict],
    ) -> str:
        videos_sample = sorted(
            videos, key=lambda v: v.get("published_at", ""), reverse=True
        )[:20]

        return (
            "You are an expert YouTube creator strategist. "
            "Analyze this creator's data like a professional strategist.\n\n"
            "CREATOR PROFILE:\n"
            f"{json.dumps(profile, indent=2)}\n\n"
            "METRICS:\n"
            f"{json.dumps(metrics, indent=2)}\n\n"
            "RECENT VIDEOS (up to 20 most recent):\n"
            f"{json.dumps(videos_sample, indent=2)}\n\n"
            "TASK:\n"
            "Analyze this creator and generate 3-8 insights across categories:\n"
            "1. performance - What IS WORKING? Content/topics/formats that outperform.\n"
            "2. growth_problems - What is UNDERPERFORMING or declining?\n"
            "3. opportunities - What CONTENT GAPS or untapped potential exists?\n\n"
            "RULES:\n"
            "- Use ACTUAL data from the videos and metrics provided\n"
            "- Compare winning vs losing content explicitly\n"
            "- Find patterns in topics, duration, upload timing, engagement\n"
            "- Explain WHY something is working or failing\n"
            "- Be specific (use numbers, topic names, percentages)\n"
            "- Do NOT give generic advice like 'make better content'\n"
            "- If there's insufficient data for a category, skip it\n"
            "- Assign confidence based on how much data supports the insight\n"
            "- priority: 'high' (strong signal), 'medium' (moderate), 'low' (weak signal)\n\n"
            "Return ONLY valid JSON with this exact structure, no other text:\n"
            "{\n"
            '  "insights": [\n'
            "    {\n"
            '      "type": "performance|growth_problems|opportunities",\n'
            '      "title": "Short, specific headline",\n'
            '      "description": "Detailed explanation with data references",\n'
            '      "priority": "high|medium|low",\n'
            '      "confidence": 0.0\n'
            "    }\n"
            "  ]\n"
            "}"
        )

    @staticmethod
    def _validate_insights(insights: list[dict]) -> list[dict]:
        valid_types = {"performance", "growth_problems", "opportunities"}
        valid_priorities = {"high", "medium", "low"}
        validated = []

        for insight in insights:
            if not isinstance(insight, dict):
                continue
            insight_type = insight.get("type", "")
            if insight_type not in valid_types:
                continue
            title = insight.get("title", "").strip()
            if not title:
                continue
            description = insight.get("description", "").strip()
            if not description:
                continue
            priority = insight.get("priority", "medium")
            if priority not in valid_priorities:
                priority = "medium"
            confidence = float(insight.get("confidence", 0.5))
            confidence = max(0.0, min(1.0, confidence))

            validated.append({
                "type": insight_type,
                "title": title,
                "description": description,
                "priority": priority,
                "confidence": confidence,
                "source": "llm",
                "metadata_json": {},
            })

        return validated
