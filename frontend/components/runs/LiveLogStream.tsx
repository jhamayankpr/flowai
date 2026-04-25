"use client";

import { useEffect, useState } from "react";
import { ScrollArea } from "@/components/ui/scroll-area";
import { buildRunWebSocketUrl, parseRunEvent } from "@/lib/websocket";

type Line = { ts: string; text: string };

export function LiveLogStream({ runId, token }: { runId: string; token: string }) {
  const [lines, setLines] = useState<Line[]>([]);

  useEffect(() => {
    if (!runId || !token) return;
    const u = buildRunWebSocketUrl(runId, token);
    const ws = new WebSocket(u);
    ws.onmessage = (ev) => {
      const p = parseRunEvent(ev.data as string);
      if (!p) {
        setLines((prev) => [
          ...prev,
          { ts: new Date().toISOString(), text: String(ev.data).slice(0, 2_000) },
        ]);
        return;
      }
      const pl = p.payload;
      if (p.type === "log_chunk" && "token" in pl && pl.token) {
        setLines((prev) => [
          ...prev,
          { ts: p.ts, text: String(pl.token) },
        ]);
        return;
      }
      if (p.type === "log_chunk" && "tool" in pl) {
        setLines((prev) => [
          ...prev,
          { ts: p.ts, text: `[tool ${pl.tool as string}] ${String((pl as { result_preview?: string }).result_preview ?? "")}` },
        ]);
      }
    };
    return () => {
      ws.close();
    };
  }, [runId, token]);

  return (
    <div className="h-64 rounded-lg border border-border bg-background/50">
      <div className="border-b border-border px-2 py-1 text-xs text-muted-foreground">Live stream</div>
      <ScrollArea className="h-56 p-2">
        <pre className="whitespace-pre-wrap font-mono text-xs leading-relaxed text-emerald-100/90">
          {lines.map((l, i) => (
            <span key={`${i}-${l.ts}`}>{l.text}</span>
          ))}
        </pre>
      </ScrollArea>
    </div>
  );
}
