from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.background_job import BackgroundJob


class BackgroundJobRepository:

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        job_type: str,
    ) -> BackgroundJob:

        job = BackgroundJob(
            user_id=user_id,
            job_type=job_type,
        )

        db.add(job)
        db.flush()
        db.refresh(job)

        return job

    @staticmethod
    def get_by_id(
        db: Session,
        job_id: int,
    ) -> BackgroundJob | None:

        return (
            db.query(BackgroundJob)
            .filter(BackgroundJob.id == job_id)
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 20,
    ) -> list[BackgroundJob]:

        return (
            db.query(BackgroundJob)
            .filter(BackgroundJob.user_id == user_id)
            .order_by(BackgroundJob.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def update_status(
        db: Session,
        job: BackgroundJob,
        *,
        status: str,
        progress: float | None = None,
        error: str | None = None,
    ) -> BackgroundJob:

        job.status = status
        if progress is not None:
            job.progress = progress
        if error is not None:
            job.error = error
        if status in ("completed", "failed"):
            job.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

        db.flush()
        db.refresh(job)

        return job
