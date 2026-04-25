import type { RunEvent } from "@/types";

function toWsBase(httpUrl: string): { protocol: string; host: string } {
  try {
    const u = new URL(httpUrl);
    return {
      protocol: u.protocol === "https:" ? "wss:" : "ws:",
      host: u.host,
    };
  } catch {
    return { protocol: "ws:", host: "localhost:8000" };
  }
}

export function buildRunWebSocketUrl(runId: string, token: string): string {
  const b = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";
  let protocol: string;
  let host: string;
  if (b.startsWith("http")) {
    const x = toWsBase(b);
    protocol = x.protocol;
    host = x.host;
  } else if (b.startsWith("ws://") || b.startsWith("wss://")) {
    const u = new URL(b);
    protocol = u.protocol;
    host = u.host;
  } else {
    protocol = "ws:";
    host = b.replace(/^\/*/, "");
  }
  const u = new URL(`http://local/ws/${runId}`);
  u.searchParams.set("token", token);
  return `${protocol}//${host}/ws/${runId}?token=${encodeURIComponent(token)}`;
}

export function parseRunEvent(raw: string): RunEvent | null {
  try {
    return JSON.parse(raw) as RunEvent;
  } catch {
    return null;
  }
}
