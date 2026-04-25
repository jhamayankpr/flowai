"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ReactFlowProvider } from "reactflow";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { AppNav } from "@/components/AppNav";
import { WorkflowCanvas, emptyWorkflow } from "@/components/workflow/WorkflowCanvas";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { apiFetch } from "@/lib/api";
import { useWorkflowStore } from "@/lib/store";
import type { Edge, Node } from "reactflow";

type Wf = {
  id: string;
  name: string;
  description: string | null;
  definition: { nodes: Node[]; edges: Edge[] };
};

export default function WorkflowEditorPage() {
  const params = useParams();
  const id = String(params.id);
  const { data: session } = useSession();
  const token = session?.backendToken;
  const loadWorkflow = useWorkflowStore((s) => s.loadWorkflow);
  const nodes = useWorkflowStore((s) => s.nodes);
  const edges = useWorkflowStore((s) => s.edges);
  const setSelected = useWorkflowStore((s) => s.setSelectedWorkflowId);
  const [name, setName] = useState("");
  const [desc, setDesc] = useState("");
  const qc = useQueryClient();

  const q = useQuery({
    queryKey: ["workflow", id, token],
    enabled: Boolean(token) && Boolean(id),
    queryFn: () => apiFetch<Wf>(`/api/workflows/${id}`, token),
  });

  useEffect(() => {
    setSelected(id);
    return () => setSelected(null);
  }, [id, setSelected]);

  useEffect(() => {
    if (!q.data) return;
    setName(q.data.name);
    setDesc(q.data.description ?? "");
    const def = q.data.definition;
    if (def.nodes?.length) {
      loadWorkflow(def.nodes as Node[], def.edges as Edge[]);
    } else {
      const e = emptyWorkflow();
      loadWorkflow(e.nodes, e.edges);
    }
  }, [q.data, loadWorkflow]);

  const save = useMutation({
    mutationFn: async () => {
      if (!token) throw new Error("no token");
      return apiFetch<Wf>(`/api/workflows/${id}`, token, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          description: desc,
          definition: { nodes, edges },
        }),
      });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["workflow", id] }),
  });

  const runWf = useMutation({
    mutationFn: async () => {
      if (!token) throw new Error("no token");
      return apiFetch<{ run_id: string }>(`/api/workflows/${id}/run`, token, {
        method: "POST",
      });
    },
    onSuccess: (d) => {
      window.location.href = `/runs/${d.run_id}`;
    },
  });

  const onSave = useCallback(() => {
    save.mutate();
  }, [save]);

  return (
    <div className="min-h-screen">
      <AppNav />
      <div className="mx-auto max-w-6xl space-y-4 p-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="min-w-[200px] flex-1 space-y-1">
            <Label htmlFor="name">Name</Label>
            <Input id="name" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="min-w-[200px] flex-1 space-y-1">
            <Label htmlFor="desc">Description</Label>
            <Input id="desc" value={desc} onChange={(e) => setDesc(e.target.value)} />
          </div>
          <Button type="button" onClick={onSave} disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save"}
          </Button>
          <Button
            type="button"
            variant="secondary"
            onClick={() => runWf.mutate()}
            disabled={runWf.isPending}
          >
            {runWf.isPending ? "Starting…" : "Run workflow"}
          </Button>
        </div>
        {q.isError && <p className="text-sm text-rose-400">{(q.error as Error).message}</p>}
        {save.isError && <p className="text-sm text-rose-400">{(save.error as Error).message}</p>}
        {runWf.isError && <p className="text-sm text-rose-400">{(runWf.error as Error).message}</p>}
        <ReactFlowProvider>
          <WorkflowCanvas />
        </ReactFlowProvider>
        <p className="text-xs text-muted-foreground">
          Tip: connect nodes, double-click a node in the list (future) to edit prompts. <Link className="text-primary" href="/workflows">Back to list</Link>
        </p>
      </div>
    </div>
  );
}
