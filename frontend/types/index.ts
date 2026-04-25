import type { Edge, Node } from "reactflow";

export type NodeKind =
  | "TriggerNode"
  | "aiAgent"
  | "condition"
  | "output"
  | "ConditionNode"
  | "OutputNode";

export interface AIAgentData {
  label: string;
  systemPrompt: string;
  userInstruction: string;
  model: string;
  tools: string[];
  maxRetries: number;
}

export interface ConditionData {
  label: string;
  expression: string;
}

export interface OutputData {
  label: string;
}

export interface TriggerData {
  label: string;
}

export type FlowNode = Node<AIAgentData | ConditionData | OutputData | TriggerData>;
export type FlowEdge = Edge;

export interface WorkflowDefinition {
  nodes: FlowNode[];
  edges: Array<{
    id: string;
    source: string;
    target: string;
    sourceHandle?: string | null;
  }>;
}

export type TaskStatus = "pending" | "running" | "completed" | "failed" | "retrying" | "dead_letter" | "cancelled";

export interface TaskRecord {
  id: string;
  run_id: string;
  node_id: string;
  status: TaskStatus;
  attempt_count: number;
  output: Record<string, unknown> | null;
  started_at: string | null;
  finished_at: string | null;
  last_error: string | null;
}

export interface RunRecord {
  id: string;
  workflow_id: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  total_tokens: number;
  error: string | null;
  tasks: TaskRecord[];
}

export interface RunEvent {
  type: string;
  run_id: string;
  ts: string;
  payload: Record<string, unknown>;
}
