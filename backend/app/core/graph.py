from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Set


@dataclass
class NodeDef:
    id: str
    type: str
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def is_trigger(self) -> bool:
        return self.type in ("trigger", "TriggerNode", "input")

    @property
    def is_output(self) -> bool:
        return self.type in ("output", "OutputNode")

    @property
    def is_agent(self) -> bool:
        return self.type in ("aiAgent", "default")

    @property
    def is_condition(self) -> bool:
        return self.type in ("condition", "ConditionNode")


@dataclass
class EdgeDef:
    id: str
    source: str
    target: str
    source_handle: str | None = None


@dataclass
class WorkflowGraph:
    nodes: dict[str, NodeDef]
    edges: list[EdgeDef]
    outgoing: dict[str, list[EdgeDef]]
    incoming: dict[str, list[EdgeDef]]

    def predecessors(self, node_id: str) -> list[str]:
        return [e.source for e in self.incoming.get(node_id, [])]

    def successors(self, node_id: str) -> list[EdgeDef]:
        return list(self.outgoing.get(node_id, []))


def parse_workflow_json(definition: dict[str, Any]) -> WorkflowGraph:
    raw_nodes: List[dict[str, Any]] = definition.get("nodes", [])
    raw_edges: List[dict[str, Any]] = definition.get("edges", [])

    nodes: dict[str, NodeDef] = {}
    for n in raw_nodes:
        nid = str(n.get("id", ""))
        ntype = str(n.get("type", "aiAgent"))
        data = n.get("data")
        if not isinstance(data, dict):
            data = {}
        nodes[nid] = NodeDef(id=nid, type=ntype, data=data)

    edges: list[EdgeDef] = []
    for e in raw_edges:
        eid = str(e.get("id", f"{e.get('source')}-{e.get('target')}"))
        sh = e.get("sourceHandle") or e.get("sourcehandle")
        edges.append(
            EdgeDef(
                id=eid,
                source=str(e["source"]),
                target=str(e["target"]),
                source_handle=str(sh) if sh is not None else None,
            )
        )

    outgoing: dict[str, list[EdgeDef]] = {}
    incoming: dict[str, list[EdgeDef]] = {}
    for e in edges:
        outgoing.setdefault(e.source, []).append(e)
        incoming.setdefault(e.target, []).append(e)

    return WorkflowGraph(
        nodes=nodes,
        edges=edges,
        outgoing=outgoing,
        incoming=incoming,
    )


def propagate_skip(
    g: WorkflowGraph, skipped: set[str]
) -> set[str]:
    """If any direct predecessor of n is skipped, n becomes skipped (join-safe)."""
    new_skipped = set(skipped)
    changed = True
    while changed:
        changed = False
        for nid in g.nodes:
            if nid in new_skipped:
                continue
            preds = g.predecessors(nid)
            if not preds:
                continue
            if any(p in new_skipped for p in preds):
                new_skipped.add(nid)
                changed = True
    return new_skipped


def has_cycle(
    g: WorkflowGraph, trigger_ids: list[str] | None = None
) -> bool:
    if not g.nodes:
        return False
    visited: Set[str] = set()
    stack: Set[str] = set()

    def dfs(nid: str) -> bool:
        if nid in stack:
            return True
        if nid in visited:
            return False
        visited.add(nid)
        stack.add(nid)
        for e in g.outgoing.get(nid, []):
            if dfs(e.target):
                return True
        stack.remove(nid)
        return False

    starts = trigger_ids or [nid for nid, n in g.nodes.items() if n.is_trigger]
    if not starts:
        starts = list(g.nodes.keys())
    for s in starts:
        if s in g.nodes and dfs(s):
            return True
    return len(visited) < len(g.nodes)


def _normalize_condition_handle(h: str | None) -> str:
    if not h:
        return "default"
    hlow = h.lower()
    if "true" in hlow or hlow == "yes":
        return "true"
    if "false" in hlow or hlow == "no":
        return "false"
    return hlow


def select_successors(
    g: WorkflowGraph, node: NodeDef, result: dict[str, Any] | None
) -> list[EdgeDef]:
    edges = g.outgoing.get(node.id, [])
    if not node.is_condition:
        return edges

    route: str
    if result and "route" in result:
        route = str(result["route"]).lower()
    elif result and "value" in result and isinstance(result["value"], bool):
        route = "true" if result["value"] else "false"
    else:
        out_text = (result or {}).get("text", "") or (result or {}).get("output", "")
        route = "true" if str(out_text).lower().strip() in ("1", "true", "yes", "y") else "false"

    chosen: list[EdgeDef] = []
    for e in edges:
        sh = _normalize_condition_handle(e.source_handle)
        if route == "true" and sh in ("default", "true", "yes"):
            chosen.append(e)
        elif route == "false" and sh in ("false", "no"):
            chosen.append(e)
        # fallthrough: if only one unlabeled edge, follow it
    if not chosen and edges:
        for e in edges:
            if e.source_handle is None:
                chosen.append(e)
                break
        if not chosen:
            chosen = [edges[0]]
    return chosen
