"""Instância Celery e agenda Beat (Redis broker/backend)."""

from __future__ import annotations

from celery import Celery

from ngeo.core.config import get_settings


def create_celery_app() -> Celery:
    settings = get_settings()
    app = Celery(
        "ngeo",
        broker=settings.redis_url,
        backend=settings.redis_url,
        include=["ngeo.workers.tasks"],
    )
    app.conf.update(
        timezone="UTC",
        enable_utc=True,
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        task_track_started=True,
        broker_connection_retry_on_startup=True,
        beat_schedule={
            "pipeline-incendio-5min": {
                "task": "ngeo.workers.tasks.executar_pipeline",
                "schedule": 300.0,
            }
        },
    )
    return app


celery_app = create_celery_app()
