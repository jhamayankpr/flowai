"use client";

import { Handle, Position, type NodeProps } from "reactflow";
import { Card } from "@/components/ui/card";
import type { ConditionData } from "@/types";

export function ConditionNode({ data, selected }: NodeProps<ConditionData>) {
  return (
    <Card
      className={`min-w-[200px] border-amber-700/50 bg-amber-950/40 p-3 text-sm ${selected ? "ring-2 ring-primary" : ""}`}
    >
      <Handle type="target" position={Position.Left} className="!h-3 !w-3 !bg-amber-400" />
      <div className="font-medium text-amber-200">{data.label}</div>
      <p className="mt-1 text-xs text-muted-foreground">Expr: {data.expression}</p>
      <div className="mt-2 flex justify-between text-[10px] text-muted-foreground">
        <span>true</span>
        <span>false</span>
      </div>
      <Handle
        id="true"
        type="source"
        position={Position.Right}
        className="!h-2 !w-2 !-translate-y-1 !bg-emerald-500"
        style={{ top: "40%" }}
      />
      <Handle
        id="false"
        type="source"
        position={Position.Right}
        className="!h-2 !w-2 !translate-y-1 !bg-rose-500"
        style={{ top: "60%" }}
      />
    </Card>
  );
}
