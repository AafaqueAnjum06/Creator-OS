import time
from datetime import datetime, timezone

from sqlalchemy.orm import Session as SessionType

from app.core.config import settings
from app.core.logger import logger
from app.db.session import SessionLocal
from app.repositories.background_job_repository import (
    BackgroundJobRepository,
)
from app.services.full_sync_service import FullSyncService
from app.services.audit_log_service import AuditLogService
from app.services.metrics_service import track_sync_duration
from app.tasks.celery_app import celery_app


@celery_app.task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    soft_time_limit=1800,
    time_limit=2100,
)
def sync_youtube_channel(self, user_id: int, job_id: int):
    start_time = time.time()
    logger.info(
        "Background sync started for user_id=%d, job_id=%d",
        user_id, job_id,
    )

    db: SessionType = SessionLocal()

    try:
        BackgroundJobRepository.update_status(
            db, BackgroundJobRepository.get_by_id(db, job_id),
            status="running", progress=10.0,
        )
        db.commit()

        AuditLogService.log(
            db=db,
            action=AuditLogService.ACTIONS["SYNC_STARTED"],
            user_id=user_id,
            resource_type="background_job",
            resource_id=str(job_id),
            metadata={"job_type": "youtube_sync"},
        )

        result = FullSyncService.sync_user(db, user_id)

        BackgroundJobRepository.update_status(
            db, BackgroundJobRepository.get_by_id(db, job_id),
            status="completed", progress=100.0,
        )

        elapsed_ms = (time.time() - start_time) * 1000
        track_sync_duration(db, elapsed_ms)

        AuditLogService.log(
            db=db,
            action=AuditLogService.ACTIONS["SYNC_COMPLETED"],
            user_id=user_id,
            resource_type="background_job",
            resource_id=str(job_id),
            metadata={"duration_ms": elapsed_ms, "result": str(result)},
        )

        db.commit()

        logger.info(
            "Background sync completed for user_id=%d, job_id=%d: %s",
            user_id, job_id, result,
        )

        return result

    except Exception as exc:
        logger.error(
            "Background sync failed for user_id=%d, job_id=%d: %s",
            user_id, job_id, str(exc),
        )

        try:
            BackgroundJobRepository.update_status(
                db,
                BackgroundJobRepository.get_by_id(db, job_id),
                status="failed", error=str(exc),
            )
            db.commit()
        except Exception:
            db.rollback()

        raise self.retry(exc=exc, countdown=60)

    finally:
        db.close()


@celery_app.task(
    bind=True,
    max_retries=1,
    soft_time_limit=3600,
    time_limit=4200,
)
def sync_all_users(self):
    logger.info("Scheduled sync: starting full sync for all users")

    db: SessionType = SessionLocal()
    from app.repositories.user_repository import UserRepository

    try:
        users = UserRepository.get_all(db)
        dispatched = 0

        for user in users:
            try:
                job = BackgroundJobRepository.create(
                    db,
                    user_id=user.id,
                    job_type="youtube_sync",
                )
                db.commit()

                sync_youtube_channel.delay(
                    user_id=user.id,
                    job_id=job.id,
                )
                dispatched += 1

            except Exception as e:
                logger.error(
                    "Failed to dispatch sync for user %d: %s",
                    user.id, str(e),
                )
                db.rollback()

        logger.info(
            "Scheduled sync: dispatched %d sync jobs for %d users",
            dispatched, len(users),
        )

        from app.tasks.creator_tasks import run_creator_analysis
        for user in users:
            try:
                run_creator_analysis.delay(user_id=user.id)
            except Exception as e:
                logger.error(
                    "Failed to dispatch analysis for user %d: %s",
                    user.id, str(e),
                )

        logger.info(
            "Scheduled sync: dispatched %d analysis jobs",
            len(users),
        )

        return {"users": len(users), "sync_dispatched": dispatched}

    except Exception as exc:
        logger.error("Scheduled sync failed: %s", str(exc))
        raise

    finally:
        db.close()
