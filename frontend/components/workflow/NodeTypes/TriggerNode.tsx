"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import { Card } from "@/components/ui/card";
import type { TriggerData } from "@/types";

export function TriggerNode({ data, selected }: NodeProps<TriggerData>) {
  return (
    <Card
      className={`min-w-[140px] border-emerald-700/50 bg-emerald-950/40 p-3 text-sm ${selected ? "ring-2 ring-primary" : ""}`}
    >
      <div className="font-medium text-emerald-200">{data.label}</div>
      <p className="mt-1 text-xs text-muted-foreground">Workflow start</p>
      <Handle type="source" position={Position.Right} className="!h-3 !w-3 !bg-emerald-400" />
    </Card>
  );
}
