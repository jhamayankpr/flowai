"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import { Card } from "@/components/ui/card";
import type { AIAgentData } from "@/types";

export function AIAgentNode({ data, selected }: NodeProps<AIAgentData>) {
  return (
    <Card
      className={`min-w-[220px] max-w-[280px] border-sky-700/50 bg-sky-950/40 p-3 text-sm ${selected ? "ring-2 ring-primary" : ""}`}
    >
      <Handle type="target" position={Position.Left} className="!h-3 !w-3 !bg-sky-400" />
      <div className="font-medium text-sky-200">{data.label}</div>
      <p className="mt-1 line-clamp-2 text-xs text-muted-foreground">{data.systemPrompt}</p>
      <p className="mt-1 text-xs text-sky-300/80">Model: {data.model}</p>
      <p className="text-xs text-muted-foreground">Retries: {data.maxRetries}</p>
      <Handle type="source" position={Position.Right} className="!h-3 !w-3 !bg-sky-400" />
    </Card>
  );
}
