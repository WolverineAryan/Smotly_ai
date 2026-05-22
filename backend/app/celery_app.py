from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "smotly",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.services.latex_compiler",
        "app.services.ai_generator",
    ]
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,
    task_soft_time_limit=240,
    worker_max_tasks_per_child=100,
    worker_prefetch_multiplier=1,
)

# Configure queues
celery_app.conf.task_routes = {
    "app.services.latex_compiler.*": {"queue": "latex"},
    "app.services.ai_generator.*": {"queue": "default"},
}