"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import { Card } from "@/components/ui/card";
import type { OutputData } from "@/types";

export function OutputNode({ data, selected }: NodeProps<OutputData>) {
  return (
    <Card
      className={`min-w-[140px] border-violet-700/50 bg-violet-950/40 p-3 text-sm ${selected ? "ring-2 ring-primary" : ""}`}
    >
      <Handle type="target" position={Position.Left} className="!h-3 !w-3 !bg-violet-400" />
      <div className="font-medium text-violet-200">{data.label}</div>
      <p className="mt-1 text-xs text-muted-foreground">Final output / sink</p>
    </Card>
  );
}
