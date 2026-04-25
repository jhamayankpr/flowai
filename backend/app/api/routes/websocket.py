from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import decode_nextauth_jwt, get_or_create_user_from_jwt
from app.db.database import AsyncSessionLocal
from app.models import Run, Workflow

router = APIRouter()


@router.websocket("/ws/{run_id}")
async def run_socket(
    websocket: WebSocket,
    run_id: uuid.UUID,
) -> None:
    await websocket.accept()
    s = get_settings()
    rurl = s.redis_url
    token = websocket.query_params.get("token", "")
    if not token:
        try:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="missing token"
            )
        except (RuntimeError, OSError) as e:  # noqa: BLE001
            pass
        return
    claims = decode_nextauth_jwt(token)
    if not claims:
        try:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION, reason="invalid token"
            )
        except (RuntimeError, OSError) as e:  # noqa: BLE001
            pass
        return
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user_from_jwt(session, claims)
        run = await session.get(Run, run_id)
        if not run:
            try:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="not found"
                )
            except (RuntimeError, OSError) as e:  # noqa: BLE001
                pass
            return
        wf = await session.get(Workflow, run.workflow_id)
        if not wf or wf.user_id != user.id:
            try:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION, reason="forbidden"
                )
            except (RuntimeError, OSError) as e:  # noqa: BLE001
                pass
            return

    ar = await aioredis.from_url(
        rurl, decode_responses=True, encoding="utf-8", encoding_errors="strict"
    )
    pub = ar.pubsub()
    ch = f"flowai:run:{run_id}"
    await pub.subscribe(ch)
    try:
        await websocket.send_json(
            {
                "type": "ready",
                "run_id": str(run_id),
                "ts": datetime.now(timezone.utc).isoformat(),
            }
        )
        while True:
            m = await pub.get_message(ignore_subscribe_messages=True, timeout=30.0)
            if m is None:
                await websocket.send_text(
                    json.dumps(
                        {
                            "type": "ping",
                            "ts": datetime.now(timezone.utc).isoformat(),
                        }
                    )
                )
                continue
            d = m.get("data")
            if d is None:
                continue
            if isinstance(d, (bytes, bytearray)):
                d = d.decode("utf-8", errors="replace")
            await websocket.send_text(d)
    except WebSocketDisconnect:
        pass
    except Exception:  # noqa: BLE001
        try:
            await websocket.close(
                code=status.WS_1011_INTERNAL_ERROR, reason="error"
            )
        except (RuntimeError, OSError) as e:  # noqa: BLE001
            pass
    finally:
        await pub.unsubscribe(ch)
        await ar.close()
