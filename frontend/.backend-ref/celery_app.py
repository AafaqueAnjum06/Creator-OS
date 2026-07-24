from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "creator_analytics",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=1800,
    task_time_limit=2100,
    task_default_retry_delay=60,
    task_max_retries=3,
    result_expires=86400,
    beat_schedule={
        "sync-all-users-every-6-hours": {
            "task": "app.tasks.sync_tasks.sync_all_users",
            "schedule": crontab(hour="*/6"),
            "options": {"expires": 600},
        },
    },
)

# Import task modules to register them with the Celery worker
from app.tasks import sync_tasks  # noqa: F401, E402
from app.tasks import creator_tasks  # noqa: F401, E402
from app.tasks import creator_analysis_task  # noqa: F401, E402
from app.tasks import sync_all_users  # noqa: F401, E402
