"use client";

import { useQuery } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { AppNav } from "@/components/AppNav";
import { apiFetch } from "@/lib/api";
import { LiveLogStream } from "@/components/runs/LiveLogStream";
import { TaskStatusCard } from "@/components/runs/TaskStatusCard";
import type { RunRecord, TaskStatus } from "@/types";
import { Badge } from "@/components/ui/badge";

function statusColor(s: string) {
  if (s === "completed") return "success" as const;
  if (s === "running" || s === "pending") return "warning" as const;
  if (s === "failed") return "error" as const;
  return "default" as const;
}

export function RunDashboard({ runId }: { runId: string }) {
  const { data: session } = useSession();
  const token = session?.backendToken;
  const q = useQuery({
    queryKey: ["run", runId, token],
    enabled: Boolean(token) && Boolean(runId),
    refetchInterval: 2_000,
    queryFn: () => apiFetch<RunRecord>(`/api/runs/${runId}`, token),
  });

  if (!token) {
    return <p className="p-4 text-sm">Sign in to view runs.</p>;
  }
  if (q.isError) {
    return <p className="p-4 text-rose-400">{(q.error as Error).message}</p>;
  }
  if (!q.data) {
    return <p className="p-4 text-sm text-muted-foreground">Loading run…</p>;
  }
  const r = q.data;
  return (
    <div className="min-h-screen">
      <AppNav />
      <div className="mx-auto max-w-5xl space-y-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h1 className="text-2xl font-bold">Run</h1>
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Badge variant={statusColor(r.status)}>{r.status}</Badge>
            <span>workflow {r.workflow_id}</span>
          </div>
        </div>
        {r.error ? <p className="text-sm text-rose-400">{r.error}</p> : null}
        <LiveLogStream runId={runId} token={token} />
        <div className="grid gap-2 md:grid-cols-2">
          {r.tasks.map((t) => (
            <TaskStatusCard key={t.id} task={{ ...t, status: t.status as TaskStatus }} />
          ))}
        </div>
        <p className="text-xs text-muted-foreground">
          Tokens: {r.total_tokens} — Refreshes every 2s (REST). WebSocket for live log lines.
        </p>
      </div>
    </div>
  );
}
