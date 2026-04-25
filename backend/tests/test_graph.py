from app.core import graph, orchestrator


def test_topological_parse_and_no_cycle() -> None:
    d: dict = {
        "nodes": [
            {"id": "a", "type": "TriggerNode", "data": {}},
            {"id": "b", "type": "aiAgent", "data": {}},
        ],
        "edges": [{"id": "e1", "source": "a", "target": "b"}],
    }
    g = graph.parse_workflow_json(d)
    assert g.nodes["a"].is_trigger
    assert graph.has_cycle(g) is False
    ok, _ = orchestrator.validate_no_cycle(d)
    assert ok is True


def test_detects_directed_cycle() -> None:
    d: dict = {
        "nodes": [
            {"id": "a", "type": "TriggerNode", "data": {}},
            {"id": "b", "type": "aiAgent", "data": {}},
        ],
        "edges": [
            {"id": "e1", "source": "a", "target": "b"},
            {"id": "e2", "source": "b", "target": "a"},
        ],
    }
    g = graph.parse_workflow_json(d)
    assert graph.has_cycle(g) is True
    valid, _ = orchestrator.validate_no_cycle(d)
    assert valid is False
