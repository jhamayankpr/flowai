"use client";

import { useCallback } from "react";
import { useReactFlow } from "reactflow";
import { Button } from "@/components/ui/button";
import {
  defaultAIAgentNode,
  defaultConditionNode,
  defaultOutputNode,
  defaultTriggerNode,
  useWorkflowStore,
} from "@/lib/store";

function newId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `n-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function WorkflowToolbar() {
  const { project } = useReactFlow();
  const setNodes = useWorkflowStore((s) => s.setNodes);
  const nodes = useWorkflowStore((s) => s.nodes);

  const add = useCallback(
    (kind: "trigger" | "ai" | "condition" | "output") => {
      const id = newId();
      const pos = project({ x: 120, y: 80 });
      let n = defaultTriggerNode(id);
      if (kind === "ai") n = { ...defaultAIAgentNode(id), position: pos };
      else if (kind === "condition") n = { ...defaultConditionNode(id), position: pos };
      else if (kind === "output") n = { ...defaultOutputNode(id), position: pos };
      else n = { ...n, position: pos };
      setNodes([...nodes, n]);
    },
    [nodes, project, setNodes]
  );

  return (
    <div className="flex flex-wrap gap-2 rounded-lg border border-border bg-card/80 p-2 backdrop-blur">
      <Button type="button" size="sm" variant="secondary" onClick={() => add("trigger")}>
        + Trigger
      </Button>
      <Button type="button" size="sm" onClick={() => add("ai")}>
        + AI Agent
      </Button>
      <Button type="button" size="sm" variant="outline" onClick={() => add("condition")}>
        + Condition
      </Button>
      <Button type="button" size="sm" variant="outline" onClick={() => add("output")}>
        + Output
      </Button>
    </div>
  );
}
