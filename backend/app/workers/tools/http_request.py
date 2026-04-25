from __future__ import annotations

import json
from typing import Any, List, Optional

import httpx

from app.core.logging_config import get_logger

log = get_logger("flowai.tools.http_request")

_MAX_BODY = 256_000


def send_http_request(
    method: str,
    url: str,
    headers_json: str = "{}",
    body: str = "",
) -> str:
    method_u = (method or "GET").upper()
    try:
        headers: dict[str, str] = json.loads(headers_json or "{}")
    except json.JSONDecodeError:
        headers = {}
    with httpx.Client(follow_redirects=True, timeout=30.0) as client:
        r = client.request(
            method_u,
            url,
            headers=headers,
            content=body.encode() if body else None,
        )
    text = (r.text or "")[:_MAX_BODY]
    return json.dumps(
        {
            "status_code": r.status_code,
            "url": str(r.url),
            "headers": {k: v for k, v in r.headers.items() if k.lower() in ("content-type", "server")},
            "text": text,
        }
    )
