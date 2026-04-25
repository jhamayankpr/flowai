from __future__ import annotations

import json
import math
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Memory
from app.core.logging_config import get_logger

log = get_logger("flowai.tools.memory_store")


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _embed_openai_1536(content: str) -> Optional[List[float]]:
    s = get_settings()
    if not s.openai_api_key:
        return None
    try:
        from openai import OpenAI

        c = OpenAI(api_key=s.openai_api_key)
        r = c.embeddings.create(model="text-embedding-3-small", input=content)
        v = list(r.data[0].embedding)
        if len(v) < 1536:
            v = v + [0.0] * (1536 - len(v))
        if len(v) > 1536:
            v = v[:1536]
        return v
    except Exception:  # noqa: BLE001
        log.exception("openai_embed_failed")
        return None


def _vec_from_db(raw: object) -> List[float]:
    if raw is None:
        return []
    if isinstance(raw, (list, tuple)):
        return [float(x) for x in raw]
    s = str(raw).strip("[]")
    if not s:
        return []
    return [float(x) for x in s.split(",")]


def save_to_memory_db(session: Session, user_id: uuid.UUID, content: str) -> str:
    emb = _embed_openai_1536(content)
    m = Memory(
        user_id=user_id,
        content=content,
        embedding=emb,
    )
    session.add(m)
    session.commit()
    session.refresh(m)
    return json.dumps(
        {
            "ok": True,
            "id": str(m.id),
            "embedded": emb is not None,
        }
    )


def search_memory_db(
    session: Session, user_id: uuid.UUID, query: str, k: int = 5
) -> str:
    v = _embed_openai_1536(query)
    rows: list[Memory] = list(
        session.scalars(
            select(Memory)
            .where(Memory.user_id == user_id)
            .order_by(desc(Memory.created_at))
            .limit(200)
        )
    )
    if v and rows and rows[0].embedding is not None:
        scored: list[tuple[Memory, float]] = []
        for m in rows:
            if m.embedding is None:
                continue
            mv = _vec_from_db(m.embedding)
            if len(mv) < 2:
                continue
            if len(mv) != 1536:
                mv = (mv + [0.0] * 1536)[:1536]
            scored.append((m, _cosine(v, mv)))
        scored.sort(key=lambda x: x[1], reverse=True)
        out = [
            {
                "id": str(m.id),
                "content": m.content[:4_000],
                "score": float(s),
            }
            for m, s in scored[:k]
        ]
    else:
        like = f"%{query.strip()}%" if query.strip() else "%"
        subset = [m for m in rows if query.lower() in m.content.lower()][:k]
        out = [
            {
                "id": str(m.id),
                "content": m.content[:4_000],
                "score": 0.0,
            }
            for m in subset
        ]
    return json.dumps({"ok": True, "results": out})
