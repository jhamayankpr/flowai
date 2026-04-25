"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { AppNav } from "@/components/AppNav";
import { apiFetch } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type Wf = {
  id: string;
  name: string;
  description: string | null;
  updated_at: string;
};

export default function WorkflowsPage() {
  const { data: session, status } = useSession();
  const token = session?.backendToken;

  const q = useQuery({
    queryKey: ["workflows", token],
    enabled: Boolean(token),
    queryFn: () => apiFetch<Wf[]>("/api/workflows", token),
  });

  const create = async () => {
    if (!token) return;
    const name = `Workflow ${new Date().toISOString().slice(0, 19)}`;
    const body = await apiFetch<Wf>("/api/workflows", token, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name,
        description: "New workflow",
        definition: { nodes: [], edges: [] },
      }),
    });
    window.location.href = `/workflows/${body.id}`;
  };

  if (status === "loading") {
    return <p className="p-6 text-sm text-muted-foreground">Loading session…</p>;
  }

  return (
    <div className="min-h-screen">
      <AppNav />
      <div className="mx-auto max-w-4xl space-y-6 p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-2xl font-bold">Workflows</h1>
          <Button type="button" onClick={() => void create()} disabled={!token}>
            New workflow
          </Button>
        </div>
        {q.isError && (
          <p className="text-sm text-rose-400">{(q.error as Error).message}</p>
        )}
        <div className="grid gap-3">
          {(q.data ?? []).map((w) => (
            <Link key={w.id} href={`/workflows/${w.id}`}>
              <Card className="transition hover:border-primary/50">
                <CardHeader className="pb-2">
                  <CardTitle className="text-base">{w.name}</CardTitle>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  Updated {new Date(w.updated_at).toLocaleString()}
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
