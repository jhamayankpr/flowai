from __future__ import annotations

import json
import uuid
from typing import AsyncIterator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user
from app.api.schemas.runs import RunRead
from app.db.database import get_session
from app.models import User, Run, Workflow

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("", response_model=List[RunRead])
async def list_runs(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Run]:
    res = await session.execute(
        select(Run)
        .join(Workflow, Run.workflow_id == Workflow.id)
        .where(Workflow.user_id == user.id)
        .options(selectinload(Run.tasks))  # type: ignore[arg-type]
        .order_by(Run.id.desc())
    )
    rows = list(res.scalars().unique().all())
    for r in rows:
        if r.tasks:
            r.tasks.sort(key=lambda t: t.node_id)
    return rows


@router.get("/{run_id}", response_model=RunRead)
async def get_run(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Run:
    r = await session.execute(
        select(Run)
        .options(selectinload(Run.tasks))  # type: ignore[arg-type]
        .where(Run.id == run_id)
    )
    run = r.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    wf = await session.get(Workflow, run.workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if run.tasks:
        run.tasks.sort(key=lambda t: t.node_id)
    return run


@router.get("/{run_id}/events")
async def run_events(
    run_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> StreamingResponse:
    r = await session.get(Run, run_id)
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    wf = await session.get(Workflow, r.workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    import redis.asyncio as aioredis
    from app.core.config import get_settings

    s = get_settings()
    rurl = s.redis_url

    async def gen() -> AsyncIterator[bytes]:
        ar = await aioredis.from_url(
            rurl, decode_responses=True, encoding="utf-8", encoding_errors="strict"
        )
        pub = ar.pubsub()
        await pub.subscribe(f"flowai:run:{run_id}")
        try:
            yield f"data: {json.dumps({'type': 'ready', 'run_id': str(run_id)})}\n\n".encode()
            while True:
                m = await pub.get_message(ignore_subscribe_messages=True, timeout=30.0)
                if m is None:
                    yield b": keepalive\n\n"
                    continue
                d = m.get("data")
                if d is None:
                    continue
                if isinstance(d, (bytes, bytearray)):
                    d = d.decode("utf-8", errors="replace")
                yield f"data: {d}\n\n".encode()
        finally:
            await pub.unsubscribe()
            await ar.close()

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
