from __future__ import annotations

from typing import Any, List, Set, Tuple

from app.core.graph import (
    NodeDef,
    WorkflowGraph,
    has_cycle,
    parse_workflow_json,
    select_successors,
    propagate_skip,
)


def validate_no_cycle(definition: dict[str, Any]) -> Tuple[bool, str]:
    g = parse_workflow_json(definition)
    if has_cycle(g):
        return False, "Workflow graph contains a cycle"
    return True, ""


def compute_ready(
    g: WorkflowGraph, completed: Set[str], skipped: Set[str]
) -> List[str]:
    out: list[str] = []
    for nid, n in g.nodes.items():
        if nid in completed or nid in skipped:
            continue
        preds = g.predecessors(nid)
        if not preds:
            if n.is_trigger:
                out.append(nid)
        else:
            if not all(p in completed for p in preds):
                continue
            if any(p in skipped for p in preds):
                continue
            out.append(nid)
    return out


def apply_condition_branches(
    g: WorkflowGraph,
    cond_node: NodeDef,
    result: dict[str, Any] | None,
    skipped: set[str],
) -> set[str]:
    edges = g.outgoing.get(cond_node.id, [])
    taken = select_successors(g, cond_node, result or {})
    taken_ids = {e.id for e in taken}
    new_skipped = set(skipped)
    for e in edges:
        if e.id in taken_ids:
            continue
        t = e.target
        if t in new_skipped:
            continue
        new_skipped = propagate_skip(
            g,
            new_skipped | {t},
        )
    return new_skipped
