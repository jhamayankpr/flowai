from __future__ import annotations

import uuid
from typing import Any, List, Optional, Union

from app.celery_app import celery_app
from app.core.config import get_settings
from app.core.logging_config import get_logger

log = get_logger("flowai.task_queue")

"""
Distributed queue layer: Redis-backed Celery with priority routing and
orchestrator/celery worker separation. (BullMQ is Node; Python stack uses Celery+Redis
with the same job lifecycle semantics: retries, DLQ, priorities.)
"""


def enqueue_orchestrate_run(
    run_id: Union[uuid.UUID, str],
    priority: int = 5,
) -> str:
    res = celery_app.send_task(
        "app.workers.tasks.orchestrate_run",
        args=[str(run_id)],
        queue="orchestrator",
        priority=priority,
        ignore_result=True,
    )
    return str(res.id)


def enqueue_dlx(payload: dict[str, Any]) -> str:
    """Push to a dedicated Redis list as a dead-letter log (queue semantics)."""
    from redis import Redis

    s = get_settings()
    r = Redis.from_url(s.redis_url, decode_responses=True)
    import json

    return str(r.rpush("flowai:dlq", json.dumps(payload)))
