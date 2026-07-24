import time

from sqlalchemy.orm import Session as SessionType

from app.core.logger import logger
from app.db.session import SessionLocal
from app.tasks.creator_analysis_task import CreatorAnalysisTask
from app.tasks.celery_app import celery_app
from app.services.audit_log_service import AuditLogService
from app.services.metrics_service import track_analysis_duration
from app.services.creator_score_service import CreatorScoreService


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    soft_time_limit=1800,
    time_limit=2100,
)
def run_creator_analysis(self, user_id: int):
    start_time = time.time()
    logger.info(
        "Background creator analysis started for user_id=%d",
        user_id,
    )

    db: SessionType = SessionLocal()

    try:
        result = CreatorAnalysisTask.run_for_user(db, user_id)

        CreatorScoreService.calculate_and_save(db, user_id)

        elapsed_ms = (time.time() - start_time) * 1000
        track_analysis_duration(db, elapsed_ms)

        AuditLogService.log(
            db=db,
            action=AuditLogService.ACTIONS["RECOMMENDATION_GENERATED"],
            user_id=user_id,
            resource_type="creator_analysis",
            metadata={"duration_ms": elapsed_ms, "result": str(result)},
        )

        db.commit()

        logger.info(
            "Background creator analysis completed for user_id=%d: %s",
            user_id, result,
        )

        return result

    except Exception as exc:
        db.rollback()
        logger.error(
            "Background creator analysis failed for user_id=%d: %s",
            user_id, str(exc),
        )
        raise self.retry(exc=exc, countdown=60)

    finally:
        db.close()
