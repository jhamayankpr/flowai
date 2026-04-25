from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Set

from celery import group
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.core.graph import (
    parse_workflow_json,
    NodeDef,
    propagate_skip,
)
from app.core.logging_config import get_logger
from app.core.orchestrator import (
    apply_condition_branches,
    compute_ready,
    validate_no_cycle,
)
from app.core.run_events import publish_run_event
from app.core.state_machine import assert_run_transition
from app.db.database import sync_session
from app.models import (
    Run,
    RunStatus,
    Task,
    TaskStatus,
    Workflow,
)
from app.workers.agent_worker import execute_with_retries

log = get_logger("flowai.tasks")


def _get_upstream_outputs(
    session: Session, run_id: uuid.UUID, graph, node_id: str
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for p in graph.predecessors(node_id):
        row = session.execute(
            select(Task).where(
                Task.run_id == run_id,
                Task.node_id == p,
            )
        ).scalar_one_or_none()
        if row and row.output is not None:
            out[p] = row.output
    return out


def _mark_skipped(
    session: Session,
    run_id: uuid.UUID,
    nid: str,
) -> None:
    t = session.execute(
        select(Task).where(
            Task.run_id == run_id,
            Task.node_id == nid,
        )
    ).scalar_one_or_none()
    if t is None:
        return
    t.status = TaskStatus.COMPLETED
    t.output = {
        "skipped": True,
        "text": f"Node {nid} skipped by branch or propagation.",
    }
    t.finished_at = datetime.now(timezone.utc)
    t.attempt_count = max(1, t.attempt_count)
    session.add(t)
    session.commit()
    publish_run_event(
        str(run_id),
        "task_status",
        {
            "task_id": str(t.id),
            "node_id": nid,
            "status": t.status.value,
            "attempt": t.attempt_count,
        },
    )


@celery_app.task(name="app.workers.tasks.execute_workflow_node")
def execute_workflow_node(run_id: str, node_id: str) -> dict[str, Any]:
    rid = uuid.UUID(run_id)
    with sync_session() as session:
        run = session.get(Run, rid)
        if not run:
            return {"ok": False, "error": "run not found"}
        w = session.get(Workflow, run.workflow_id)
        if not w:
            return {"ok": False, "error": "workflow not found"}
        graph = parse_workflow_json(w.definition)
        node: NodeDef | None = graph.nodes.get(node_id)
        if not node:
            return {"ok": False, "error": "node not in definition"}
        t = session.execute(
            select(Task).where(
                Task.run_id == rid,
                Task.node_id == node_id,
            )
        ).scalar_one_or_none()
        if t is None:
            return {"ok": False, "error": "task row not found"}
        upstream = _get_upstream_outputs(session, rid, graph, node_id)
        if t.status == TaskStatus.COMPLETED and t.output and t.output.get("skipped"):
            return {
                "ok": True,
                "node_id": node_id,
                "skipped": True,
                "task_id": str(t.id),
            }
        execute_with_retries(session, run, node, t, upstream)
        session.refresh(t)
        if t.status == TaskStatus.DEAD_LETTER:
            return {
                "ok": False,
                "node_id": node_id,
                "task_id": str(t.id),
                "dead_letter": True,
                "error": t.last_error,
            }
        if t.status != TaskStatus.COMPLETED:
            return {
                "ok": False,
                "node_id": node_id,
                "task_id": str(t.id),
                "status": t.status.value,
            }
        return {
            "ok": True,
            "node_id": node_id,
            "task_id": str(t.id),
        }


@celery_app.task(name="app.workers.tasks.orchestrate_run", bind=True)
def orchestrate_run(self, run_id: str) -> dict[str, Any]:
    rid = uuid.UUID(run_id)
    with sync_session() as session:
        run = session.get(Run, rid)
        if run is None:
            return {"ok": False, "error": "run not found"}
        w = session.get(Workflow, run.workflow_id)
        if w is None:
            return {"ok": False, "error": "workflow missing"}
        valid, vmsg = validate_no_cycle(w.definition)
        if not valid:
            run.status = RunStatus.FAILED
            run.error = vmsg
            run.finished_at = datetime.now(timezone.utc)
            session.add(run)
            session.commit()
            publish_run_event(
                str(rid),
                "run_status",
                {"status": run.status.value, "error": vmsg},
            )
            return {"ok": False, "error": vmsg}

        g = parse_workflow_json(w.definition)

        if run.status == RunStatus.PENDING:
            assert_run_transition(run.status, RunStatus.RUNNING)
            run.status = RunStatus.RUNNING
            run.started_at = datetime.now(timezone.utc)
            run.error = None
            session.add(run)
            session.commit()
        publish_run_event(
            str(rid),
            "run_status",
            {"status": str(run.status.value) if run.status else "unknown"},
        )
        completed: Set[str] = set()
        skipped: Set[str] = set()
        for _ in range(10_000):
            skipped = propagate_skip(g, skipped)
            for nid in list(g.nodes.keys()):
                if nid in skipped and nid not in completed:
                    _mark_skipped(session, rid, nid)
                    completed.add(nid)

            if len(completed) >= len(g.nodes):
                break
            ready = compute_ready(g, completed, skipped)
            if not ready:
                if len(completed) >= len(g.nodes):
                    break
                run.status = RunStatus.FAILED
                run.error = "deadlock: unrunnable node remains"
                run.finished_at = datetime.now(timezone.utc)
                session.add(run)
                session.commit()
                publish_run_event(
                    str(rid),
                    "run_status",
                    {
                        "status": run.status.value,
                        "error": run.error,
                    },
                )
                return {"ok": False, "error": run.error}
            gjob = group(
                execute_workflow_node.s(str(rid), node_id) for node_id in ready
            )
            res = gjob.apply_async()
            sub = res.get(timeout=3_600)
            for r in sub:
                if isinstance(r, dict) and r.get("dead_letter"):
                    run.status = RunStatus.FAILED
                    run.error = "task dead-lettered; see run tasks"
                    run.finished_at = datetime.now(timezone.utc)
                    session.add(run)
                    session.commit()
                    publish_run_event(
                        str(rid),
                        "run_status",
                        {
                            "status": run.status.value,
                            "error": run.error,
                        },
                    )
                    return {"ok": False, "error": run.error}
            for node_id in ready:
                t = session.execute(
                    select(Task).where(
                        Task.run_id == rid,
                        Task.node_id == node_id,
                    )
                ).scalar_one_or_none()
                if t and t.status == TaskStatus.COMPLETED:
                    completed.add(node_id)
                if t and t.status == TaskStatus.DEAD_LETTER:
                    run.status = RunStatus.FAILED
                    run.error = t.last_error or "dead_letter"
                    run.finished_at = datetime.now(timezone.utc)
                    session.add(run)
                    session.commit()
                    publish_run_event(
                        str(rid),
                        "run_status",
                        {
                            "status": run.status.value,
                            "error": run.error,
                        },
                    )
                    return {"ok": False, "error": run.error}
                n = g.nodes.get(node_id)
                if n and n.is_condition and t and t.output is not None:
                    skipped = apply_condition_branches(
                        g,
                        n,
                        t.output,
                        skipped,
                    )

        if run.status == RunStatus.RUNNING:
            assert_run_transition(run.status, RunStatus.COMPLETED)
            run.status = RunStatus.COMPLETED
            run.finished_at = datetime.now(timezone.utc)
            run.error = None
            session.add(run)
            session.commit()
        publish_run_event(
            str(rid),
            "run_status",
            {
                "status": str(run.status.value) if run.status else "unknown",
            },
        )
    return {"ok": True, "run_id": run_id}
