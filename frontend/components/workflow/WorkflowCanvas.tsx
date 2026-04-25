"use client";

import { useMemo } from "react";
import ReactFlow, { Background, Controls, MiniMap, type Connection, type Edge, type Node } from "reactflow";
import "reactflow/dist/style.css";
import { AIAgentNode } from "@/components/workflow/NodeTypes/AIAgentNode";
import { ConditionNode } from "@/components/workflow/NodeTypes/ConditionNode";
import { OutputNode } from "@/components/workflow/NodeTypes/OutputNode";
import { TriggerNode } from "@/components/workflow/NodeTypes/TriggerNode";
import { WorkflowToolbar } from "@/components/workflow/WorkflowToolbar";
import { useWorkflowStore } from "@/lib/store";

const nodeTypes = {
  TriggerNode,
  aiAgent: AIAgentNode,
  condition: ConditionNode,
  output: OutputNode,
};

export function WorkflowCanvas() {
  const nodes = useWorkflowStore((s) => s.nodes);
  const edges = useWorkflowStore((s) => s.edges);
  const onNodesChange = useWorkflowStore((s) => s.onNodesChange);
  const onEdgesChange = useWorkflowStore((s) => s.onEdgesChange);
  const onConnect = useWorkflowStore((s) => s.onConnect);

  const nTypes = useMemo(() => nodeTypes, []);

  return (
    <div className="h-[min(80vh,720px)] w-full rounded-lg border border-border">
      <div className="p-2">
        <WorkflowToolbar />
      </div>
      <div className="h-[min(70vh,640px)] w-full">
        <ReactFlow
          fitView
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          nodeTypes={nTypes}
          deleteKeyCode={["Backspace", "Delete"]}
          proOptions={{ hideAttribution: true }}
        >
          <Background />
          <MiniMap pannable />
          <Controls />
        </ReactFlow>
      </div>
    </div>
  );
}

export function emptyWorkflow(): { nodes: Node[]; edges: Edge[] } {
  const t = `t-${Date.now()}`;
  const a = `a-${Date.now()}`;
  return {
    nodes: [
      { id: t, type: "TriggerNode", position: { x: 0, y: 40 }, data: { label: "Start" } },
      {
        id: a,
        type: "aiAgent",
        position: { x: 220, y: 20 },
        data: {
          label: "AI Agent",
          systemPrompt: "You are a helpful research assistant. Summarize upstream text.",
          userInstruction: "",
          model: "claude-opus-4-6",
          tools: ["web_search", "run_python_code", "send_http_request", "save_to_memory", "search_memory"],
          maxRetries: 3,
        },
      },
    ],
    edges: [
      { id: `e-${t}-${a}`, source: t, target: a },
    ],
  };
}
