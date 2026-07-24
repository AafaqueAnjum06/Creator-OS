import hashlib
import json
import threading

from datetime import datetime, timezone
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.user_repository import UserRepository
from app.repositories.creator_features_repository import (
    CreatorFeaturesRepository,
)
from app.repositories.creator_analysis_run_repository import (
    CreatorAnalysisRunRepository,
)
from app.repositories.llm_usage_log_repository import LLMUsageLogRepository
from app.services.analytics_engine.creator_profile_service import (
    CreatorProfileService,
)
from app.services.analytics_engine.insight_service import InsightService
from app.services.ai_engine.recommendation_service import (
    RecommendationService,
)
from app.services.creator_memory_service import CreatorMemoryService
from app.services.decision_engine_service import DecisionEngineService
from app.services.insight_engine_service import InsightEngineService
from app.services.intelligence_recommendation_service import IntelligenceRecommendationService
from app.services.prediction_engine_service import PredictionEngineService
from app.services.ideas_engine_service import IdeasEngineService
from app.services.creator_dna_engine_service import CreatorDNAEngineService

_analysis_locks: dict[int, threading.Lock] = {}
_analysis_locks_lock = threading.Lock()


def _get_analysis_lock(user_id: int) -> threading.Lock:
    with _analysis_locks_lock:
        if user_id not in _analysis_locks:
            _analysis_locks[user_id] = threading.Lock()
        return _analysis_locks[user_id]


def _compute_analysis_hash(db: Session, user_id: int) -> str:
    from app.models.video import Video
    from app.models.video_analytics import VideoAnalytics
    from app.models.channel import Channel

    channel_ids = [
        r[0]
        for r in db.query(Channel.id).filter(Channel.user_id == user_id).all()
    ]

    if not channel_ids:
        return ""

    raw = []

    latest_video = (
        db.query(Video.published_at)
        .filter(Video.channel_id.in_(channel_ids))
        .order_by(Video.published_at.desc())
        .first()
    )
    if latest_video:
        raw.append(str(latest_video[0].timestamp()))

    video_count = (
        db.query(Video.id)
        .filter(Video.channel_id.in_(channel_ids))
        .count()
    )
    raw.append(str(video_count))

    analytics_ids = [
        r[0]
        for r in db.query(Video.id)
        .filter(Video.channel_id.in_(channel_ids))
        .all()
    ]

    if analytics_ids:
        latest_analytics = (
            db.query(VideoAnalytics.views)
            .filter(VideoAnalytics.video_id.in_(analytics_ids))
            .order_by(VideoAnalytics.views.desc())
            .first()
        )
        if latest_analytics:
            raw.append(str(latest_analytics[0]))

        agg = db.query(
            func.coalesce(func.sum(VideoAnalytics.views), 0),
            func.coalesce(func.sum(VideoAnalytics.likes), 0),
            func.coalesce(func.sum(VideoAnalytics.comments), 0),
        ).filter(VideoAnalytics.video_id.in_(analytics_ids)).first()
        if agg:
            raw.append(str(agg[0]))
            raw.append(str(agg[1]))
            raw.append(str(agg[2]))

    hash_input = "|".join(raw)
    return hashlib.sha256(hash_input.encode()).hexdigest()


def _get_last_usage_provider(db: Session, user_id: int) -> tuple[str, str]:
    logs = LLMUsageLogRepository.get_by_user_id(db, user_id, limit=1)
    if logs:
        return logs[0].provider, logs[0].model
    return "deterministic", "rule-engine"


class CreatorAnalysisTask:

    @staticmethod
    def run_for_user(
        db: Session,
        user_id: int,
    ) -> dict:
        lock = _get_analysis_lock(user_id)
        if not lock.acquire(blocking=False):
            logger.warning(
                "Analysis already in progress for user_id=%d, skipping duplicate request",
                user_id,
            )
            return {
                "status": "in_progress",
                "profile_generated": False,
                "insights_count": 0,
                "recommendations_count": 0,
                "message": "Analysis already in progress",
            }

        try:
            features = CreatorFeaturesRepository.get_by_user_id(db, user_id)
            current_hash = _compute_analysis_hash(db, user_id)

            logger.info(
                "Creator analysis start for user_id=%d (hash=%s)",
                user_id, current_hash or "(empty)",
            )

            # Task 7: AI Cost Protection - skip if data hasn't changed
            if features and features.last_analysis_hash == current_hash and current_hash:
                logger.info(
                    "Skipping duplicate analysis for user_id=%d "
                    "(hash=%s matches stored hash, data unchanged)",
                    user_id, current_hash,
                )
                return {
                    "status": "skipped",
                    "profile_generated": bool(features.niche),
                    "insights_count": 0,
                    "recommendations_count": 0,
                    "current_hash": current_hash,
                    "stored_hash": features.last_analysis_hash,
                    "message": "No new data since last analysis",
                }

            profile = CreatorProfileService.generate_profile(
                db, user_id,
            )

            DecisionEngineService.compute_all_scores(db, user_id)

            insights = InsightService.generate_insights(
                db, user_id,
            )

            CreatorMemoryService.extract_memories_from_analysis(db, user_id)

            recommendations = RecommendationService.generate_recommendations(
                db, user_id, profile, insights,
            )

            structured_recs = IntelligenceRecommendationService.generate_structured_recommendations(
                db, user_id,
            )

            PredictionEngineService.predict_next_upload(db, user_id)
            PredictionEngineService.predict_next_month(db, user_id)

            IdeasEngineService.generate_ideas(db, user_id)

            CreatorMemoryService.extract_and_generate_profile(db, user_id)

            # Update hash on features (upsert handles missing features row)
            if current_hash:
                CreatorFeaturesRepository.upsert(
                    db,
                    user_id=user_id,
                    last_analysis_hash=current_hash,
                )

            # Get provider/model from the most recent usage log
            provider_name, model_name = _get_last_usage_provider(db, user_id)

            CreatorAnalysisRunRepository.create(
                db,
                user_id=user_id,
                provider=provider_name if insights and insights[0].get("source") == "llm" else "deterministic",
                model=model_name if insights and insights[0].get("source") == "llm" else "rule-engine",
                videos_analyzed=len(
                    [
                        r[0]
                        for r in db.execute(
                            text("SELECT id FROM videos WHERE channel_id IN "
                                 "(SELECT id FROM channels WHERE user_id = :uid)"),
                            {"uid": user_id},
                        ).fetchall()
                    ]
                ),
                insights_count=len(insights),
                recommendations_count=len(recommendations),
            )

            db.commit()

            result = {
                "status": "success",
                "profile_generated": bool(profile.get("niche")),
                "insights_count": len(insights),
                "recommendations_count": len(recommendations),
                "memories_extracted": True,
            }

            logger.info(
                "Creator analysis complete for user_id=%d: %s",
                user_id, result,
            )

            return result

        except Exception as e:
            db.rollback()
            logger.error(
                "Creator analysis failed for user_id=%d: %s",
                user_id, str(e),
            )
            raise
        finally:
            lock.release()

    @staticmethod
    def run_for_all_users(
        db: Session,
    ) -> list[dict]:
        users = UserRepository.get_all(db)
        results = []

        for user in users:
            try:
                result = CreatorAnalysisTask.run_for_user(
                    db, user.id,
                )
                results.append({
                    "user_id": user.id,
                    "email": user.email,
                    "result": result,
                })
            except Exception as e:
                logger.error(
                    "Failed to analyze user %s: %s",
                    user.email, str(e),
                )
                results.append({
                    "user_id": user.id,
                    "email": user.email,
                    "result": {"status": "failed", "error": str(e)},
                })

        return results
