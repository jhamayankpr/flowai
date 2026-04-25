from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Union

import redis

from app.core.config import get_settings
from app.core.logging_config import get_logger

log = get_logger("flowai.run_events")

_r: redis.Redis | None = None


def _get_redis() -> redis.Redis:
    global _r
    if _r is None:
        s = get_settings()
        _r = redis.from_url(s.redis_url, decode_responses=True)
    return _r


def run_channel_name(run_id: Union[str, uuid.UUID]) -> str:
    return f"flowai:run:{run_id}"


def publish_run_event(
    run_id: Union[str, uuid.UUID],
    event_type: str,
    payload: Dict[str, Any],
) -> None:
    r = _get_redis()
    message = {
        "type": event_type,
        "run_id": str(run_id),
        "ts": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
    }
    r.publish(run_channel_name(run_id), json.dumps(message))
