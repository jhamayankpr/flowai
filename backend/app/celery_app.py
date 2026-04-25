from __future__ import annotations

from celery import Celery
from kombu import Exchange, Queue

from app.core.config import get_settings
from app.core.logging_config import get_logger, setup_logging

log = get_logger("flowai.celery")
setup_logging()

s = get_settings()
_ex = Exchange("flowai", type="direct")

celery_app = Celery(
    "flowai",
    broker=s.celery_broker_url,
    backend=s.celery_result_backend,
    include=["app.workers.tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    task_track_started=True,
    task_default_queue="default",
    task_default_exchange="flowai",
    task_default_routing_key="default",
    task_queues=(
        Queue("default", exchange=_ex, routing_key="default"),
        Queue("orchestrator", exchange=_ex, routing_key="orchestrator"),
        Queue("agent", exchange=_ex, routing_key="agent"),
    ),
    task_routes={
        "app.workers.tasks.orchestrate_run": {"queue": "orchestrator", "routing_key": "orchestrator"},
        "app.workers.tasks.execute_workflow_node": {"queue": "agent", "routing_key": "agent"},
    },
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
)
