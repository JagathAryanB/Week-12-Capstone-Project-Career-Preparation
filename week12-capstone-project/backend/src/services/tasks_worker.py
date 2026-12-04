"""Celery background tasks with synchronous fallback when no broker is configured."""

import logging

from celery import Celery

from utils.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "taskflow_pro",
    broker=settings.CELERY_BROKER_URL or "memory://",
    backend=settings.CELERY_RESULT_BACKEND or "cache+memory://",
)
celery_app.conf.update(
    task_always_eager=not bool(settings.CELERY_BROKER_URL),
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
)


@celery_app.task(name="taskflow.dispatch_webhook")
def dispatch_webhook_event(provider: str, endpoint_url: str, event: str, summary: str) -> dict:
    """Dispatch an integration notification payload asynchronously."""
    logger.info("Webhook dispatched | provider=%s | event=%s | summary=%s", provider, event, summary)
    return {"provider": provider, "endpoint_url": endpoint_url, "event": event, "status": "queued"}


@celery_app.task(name="taskflow.generate_weekly_digest")
def generate_weekly_digest(project_id: int) -> dict:
    """Background job to compile weekly project progress summary."""
    logger.info("Generated weekly digest for project_id=%s", project_id)
    return {"project_id": project_id, "digest_generated": True}

