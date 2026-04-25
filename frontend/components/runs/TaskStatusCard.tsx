"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { TaskRecord, TaskStatus } from "@/types";

function map(status: TaskStatus) {
  if (status === "completed")
    return { v: "success" as const, label: "done" };
  if (status === "running" || status === "retrying")
    return { v: "warning" as const, label: status };
  if (status === "failed" || status === "dead_letter" || status === "cancelled")
    return { v: "error" as const, label: status };
  return { v: "default" as const, label: status };
}

export function TaskStatusCard({ task }: { task: TaskRecord }) {
  const m = map(task.status);
  return (
    <Card className="border-border">
      <CardHeader className="flex flex-row items-center justify-between gap-2 space-y-0 py-2">
        <CardTitle className="text-sm font-mono">Node {task.node_id}</CardTitle>
        <Badge variant={m.v}>
          {m.label} (×{task.attempt_count})
        </Badge>
      </CardHeader>
      <CardContent className="text-xs text-muted-foreground">
        {task.last_error ? <p className="text-rose-300">{task.last_error}</p> : null}
        {task.output && "text" in task.output && typeof (task.output as { text?: string }).text === "string" ? (
          <p className="line-clamp-4 break-words text-foreground/90">
            {(task.output as { text: string }).text}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
