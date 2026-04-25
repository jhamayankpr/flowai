import { create } from "zustand";
import { addEdge, applyEdgeChanges, applyNodeChanges, type Connection, type Edge, type EdgeChange, type Node, type NodeChange, type OnConnect, type OnEdgesChange, type OnNodesChange } from "reactflow";
import type { AIAgentData, ConditionData, OutputData, TriggerData } from "@/types";
import { newEdgeWouldCycle } from "./graph-utils";

type FlowState = {
  nodes: Node[];
  edges: Edge[];
  selectedWorkflowId: string | null;
  onNodesChange: OnNodesChange;
  onEdgesChange: OnEdgesChange;
  onConnect: OnConnect;
  setNodes: (n: Node[]) => void;
  setEdges: (e: Edge[]) => void;
  setSelectedWorkflowId: (id: string | null) => void;
  loadWorkflow: (nodes: Node[], edges: Edge[]) => void;
  reset: () => void;
};

const initial: Pick<FlowState, "nodes" | "edges" | "selectedWorkflowId"> = {
  nodes: [],
  edges: [],
  selectedWorkflowId: null,
};

export const useWorkflowStore = create<FlowState>((set, get) => ({
  ...initial,
  onNodesChange: (changes: NodeChange[]) => {
    set({ nodes: applyNodeChanges(changes, get().nodes) });
  },
  onEdgesChange: (changes: EdgeChange[]) => {
    set({ edges: applyEdgeChanges(changes, get().edges) });
  },
  onConnect: (c: Connection) => {
    const { edges } = get();
    if (!c.source || !c.target) return;
    if (newEdgeWouldCycle(c.source, c.target, edges)) {
      return;
    }
    const e: Edge = {
      id: `e-${c.source}-${c.target}-${c.sourceHandle ?? "d"}-${c.targetHandle ?? "t"}`,
      source: c.source,
      target: c.target,
      sourceHandle: c.sourceHandle,
      targetHandle: c.targetHandle,
    };
    set({ edges: addEdge(e, edges) });
  },
  setNodes: (n) => set({ nodes: n }),
  setEdges: (e) => set({ edges: e }),
  setSelectedWorkflowId: (id) => set({ selectedWorkflowId: id }),
  loadWorkflow: (nodes, edges) => set({ nodes, edges }),
  reset: () => set({ ...initial }),
}));

export function defaultTriggerNode(id: string): Node<TriggerData> {
  return { id, type: "TriggerNode", position: { x: 0, y: 0 }, data: { label: "Start" } };
}

export function defaultAIAgentNode(id: string): Node<AIAgentData> {
  return {
    id,
    type: "aiAgent",
    position: { x: 200, y: 0 },
    data: {
      label: "AI Agent",
      systemPrompt: "You are a helpful assistant in FlowAI. Use tools when needed.",
      userInstruction: "",
      model: "claude-opus-4-6",
      tools: ["web_search", "run_python_code", "send_http_request", "save_to_memory", "search_memory", "send_email"],
      maxRetries: 3,
    },
  };
}

export function defaultConditionNode(id: string): Node<ConditionData> {
  return {
    id,
    type: "condition",
    position: { x: 200, y: 120 },
    data: { label: "Condition", expression: "contains:yes" },
  };
}

export function defaultOutputNode(id: string): Node<OutputData> {
  return { id, type: "output", position: { x: 0, y: 240 }, data: { label: "Output" } };
}
