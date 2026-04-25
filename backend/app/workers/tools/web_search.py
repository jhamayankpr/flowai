from __future__ import annotations

import json
from typing import Any, List

import httpx

from app.core.config import get_settings
from app.core.logging_config import get_logger

log = get_logger("flowai.tools.web_search")


def tavily_search(query: str, max_results: int = 3) -> str:
    s = get_settings()
    if not s.tavily_api_key:
        return json.dumps(
            {
                "error": "TAVILY_API_KEY is not set",
                "results": [],
            }
        )
    url = "https://api.tavily.com/search"
    body = {
        "api_key": s.tavily_api_key,
        "query": query,
        "max_results": min(max(1, max_results), 10),
        "include_answer": True,
    }
    with httpx.Client(timeout=30.0) as client:
        r = client.post(url, json=body)
        r.raise_for_status()
        data = r.json()
    return json.dumps(
        {
            "query": query,
            "answer": data.get("answer", ""),
            "results": data.get("results", [])[: max_results],
        }
    )
