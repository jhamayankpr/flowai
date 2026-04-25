"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { AppNav } from "@/components/AppNav";
import { apiFetch } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

type RunRow = {
  id: string;
  workflow_id: string;
  status: string;
  started_at: string | null;
  finished_at: string | null;
  total_tokens: number;
  error: string | null;
};

function statusVar(s: string) {
  if (s === "completed") return "success" as const;
  if (s === "running" || s === "pending") return "warning" as const;
  if (s === "failed") return "error" as const;
  return "default" as const;
}

export default function RunsPage() {
  const { data: session, status: sess } = useSession();
  const token = session?.backendToken;
  const q = useQuery({
    queryKey: ["runs", token],
    enabled: Boolean(token),
    refetchInterval: 5_000,
    queryFn: () => apiFetch<RunRow[]>("/api/runs", token),
  });

  if (sess === "loading") {
    return <p className="p-6">Loading…</p>;
  }
  return (
    <div className="min-h-screen">
      <AppNav />
      <div className="mx-auto max-w-4xl space-y-4 p-6">
        <h1 className="text-2xl font-bold">Run history</h1>
        {q.isError && <p className="text-rose-400">{(q.error as Error).message}</p>}
        <div className="grid gap-2">
          {(q.data ?? []).map((r) => (
            <Link key={r.id} href={`/runs/${r.id}`}>
              <Card className="transition hover:border-primary/50">
                <CardHeader className="flex flex-row items-center justify-between gap-2">
                  <CardTitle className="text-base font-mono text-sm">Run {r.id}</CardTitle>
                  <Badge variant={statusVar(r.status)}>{r.status}</Badge>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Workflow {r.workflow_id} — tokens {r.total_tokens}
                  {r.finished_at && ` — ${new Date(r.finished_at).toLocaleString()}`}
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
        {(q.data ?? []).length === 0 && !q.isLoading && (
          <p className="text-sm text-muted-foreground">No runs yet. Run a workflow from the editor.</p>
        )}
      </div>
    </div>
  );
}
