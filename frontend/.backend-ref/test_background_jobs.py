from app.repositories.background_job_repository import BackgroundJobRepository


def test_create_job(db, sample_user):
    job = BackgroundJobRepository.create(
        db,
        user_id=sample_user.id,
        job_type="youtube_sync",
    )
    db.flush()

    assert job.id is not None
    assert job.job_type == "youtube_sync"
    assert job.status == "pending"
    assert job.progress == 0.0


def test_update_job_status(db, sample_user):
    job = BackgroundJobRepository.create(
        db,
        user_id=sample_user.id,
        job_type="youtube_sync",
    )
    db.flush()

    BackgroundJobRepository.update_status(
        db, job,
        status="running",
        progress=50.0,
    )
    db.flush()

    assert job.status == "running"
    assert job.progress == 50.0

    BackgroundJobRepository.update_status(
        db, job,
        status="completed",
        progress=100.0,
    )
    db.flush()

    assert job.status == "completed"
    assert job.completed_at is not None


def test_job_failure(db, sample_user):
    job = BackgroundJobRepository.create(
        db,
        user_id=sample_user.id,
        job_type="youtube_sync",
    )
    db.flush()

    BackgroundJobRepository.update_status(
        db, job,
        status="failed",
        error="Something went wrong",
    )
    db.flush()

    assert job.status == "failed"
    assert job.error == "Something went wrong"
    assert job.completed_at is not None


def test_get_job_by_id(db, sample_user):
    job = BackgroundJobRepository.create(
        db,
        user_id=sample_user.id,
        job_type="youtube_sync",
    )
    db.flush()

    fetched = BackgroundJobRepository.get_by_id(db, job.id)
    assert fetched is not None
    assert fetched.id == job.id


def test_get_jobs_by_user_id(db, sample_user):
    BackgroundJobRepository.create(
        db, user_id=sample_user.id, job_type="youtube_sync",
    )
    BackgroundJobRepository.create(
        db, user_id=sample_user.id, job_type="creator_analysis",
    )
    db.flush()

    jobs = BackgroundJobRepository.get_by_user_id(db, sample_user.id)
    assert len(jobs) == 2


def test_user_isolation_jobs(db, sample_user):
    BackgroundJobRepository.create(
        db, user_id=sample_user.id, job_type="youtube_sync",
    )
    db.flush()

    other_jobs = BackgroundJobRepository.get_by_user_id(db, 9999)
    assert len(other_jobs) == 0
