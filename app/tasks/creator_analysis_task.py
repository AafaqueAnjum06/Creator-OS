import threading

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.user_repository import UserRepository
from app.services.analytics_engine.creator_profile_service import (
    CreatorProfileService
)
from app.services.analytics_engine.insight_service import InsightService
from app.services.ai_engine.recommendation_service import (
    RecommendationService
)

_analysis_locks: dict[int, threading.Lock] = {}
_analysis_locks_lock = threading.Lock()


def _get_analysis_lock(user_id: int) -> threading.Lock:
    with _analysis_locks_lock:
        if user_id not in _analysis_locks:
            _analysis_locks[user_id] = threading.Lock()
        return _analysis_locks[user_id]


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

        logger.info(
            "Creator analysis start for user_id=%d",
            user_id
        )

        try:
            profile = CreatorProfileService.generate_profile(
                db, user_id
            )

            insights = InsightService.generate_insights(
                db, user_id
            )

            recommendations = RecommendationService.generate_recommendations(
                db, user_id, profile, insights
            )

            result = {
                "status": "success",
                "profile_generated": bool(profile.get("niche")),
                "insights_count": len(insights),
                "recommendations_count": len(recommendations),
            }

            logger.info(
                "Creator analysis complete for user_id=%d: %s",
                user_id, result
            )

            return result

        except Exception as e:
            logger.error(
                "Creator analysis failed for user_id=%d: %s",
                user_id, str(e)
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
                    db, user.id
                )
                results.append({
                    "user_id": user.id,
                    "email": user.email,
                    "result": result,
                })
            except Exception as e:
                logger.error(
                    "Failed to analyze user %s: %s",
                    user.email, str(e)
                )
                results.append({
                    "user_id": user.id,
                    "email": user.email,
                    "result": {"status": "failed", "error": str(e)},
                })

        return results
