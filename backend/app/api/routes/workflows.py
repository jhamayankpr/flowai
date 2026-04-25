from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas.workflows import (
    WorkflowCreate,
    WorkflowRead,
    WorkflowUpdate,
)
from app.core.orchestrator import validate_no_cycle
from app.db.database import get_session
from app.core.task_queue import enqueue_orchestrate_run
from app.models import User, Workflow, Run, Task, RunStatus
from app.models import TaskStatus
from pydantic import BaseModel

router = APIRouter(prefix="/workflows", tags=["workflows"])


class RunStartResponse(BaseModel):
    run_id: str
    queue_job_id: str


@router.get("", response_model=List[WorkflowRead])
async def list_workflows(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Workflow]:
    res = await session.execute(
        select(Workflow)
        .where(Workflow.user_id == user.id)
        .order_by(Workflow.updated_at.desc())
    )
    return list(res.scalars().all())


@router.post("", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    body: WorkflowCreate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Workflow:
    ok, _ = validate_no_cycle(body.definition)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid workflow: cycle"
        )
    wf = Workflow(
        user_id=user.id,
        name=body.name,
        description=body.description,
        definition=body.definition,
    )
    session.add(wf)
    await session.commit()
    await session.refresh(wf)
    return wf


@router.get("/{workflow_id}", response_model=WorkflowRead)
async def get_workflow(
    workflow_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Workflow:
    wf = await session.get(Workflow, workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return wf


@router.put("/{workflow_id}", response_model=WorkflowRead)
async def update_workflow(
    workflow_id: uuid.UUID,
    body: WorkflowUpdate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Workflow:
    wf = await session.get(Workflow, workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if body.name is not None:
        wf.name = body.name
    if body.description is not None:
        wf.description = body.description
    if body.definition is not None:
        ok, _ = validate_no_cycle(body.definition)
        if not ok:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid workflow: cycle"
            )
        wf.definition = body.definition
    wf.updated_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(wf)
    return wf


@router.delete(
    "/{workflow_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
async def delete_workflow(
    workflow_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> Response:
    wf = await session.get(Workflow, workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    await session.delete(wf)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{workflow_id}/run",
    response_model=RunStartResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def run_workflow(
    workflow_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
) -> RunStartResponse:
    wf = await session.get(Workflow, workflow_id)
    if not wf or wf.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    ok, msg = validate_no_cycle(wf.definition)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=msg or "Invalid graph"
        )
    r = Run(
        workflow_id=wf.id,
        status=RunStatus.PENDING,
    )
    session.add(r)
    await session.flush()
    g = wf.definition
    nodes: list[dict] = g.get("nodes", [])
    for n in nodes:
        nid = str(n.get("id", ""))
        if not nid:
            continue
        session.add(
            Task(
                run_id=r.id,
                node_id=nid,
                status=TaskStatus.PENDING,
            )
        )
    await session.commit()
    await session.refresh(r)
    qj = enqueue_orchestrate_run(r.id, priority=5)
    return RunStartResponse(run_id=str(r.id), queue_job_id=str(qj))
