const base = () => process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function apiFetch<T>(
  path: string,
  token: string | undefined,
  init?: RequestInit
): Promise<T> {
  const url = `${base().replace(/\/$/, "")}${path.startsWith("/") ? path : `/${path}`}`;
  const headers: HeadersInit = {
    ...(init?.headers ?? {}),
  };
  if (token) {
    (headers as Record<string, string>)["Authorization"] = `Bearer ${token}`;
  }
  const r = await fetch(url, { ...init, headers, cache: "no-store" });
  if (r.status === 204) {
    return undefined as T;
  }
  if (!r.ok) {
    const t = await r.text();
    let detail: string = t;
    try {
      const j = JSON.parse(t) as { detail?: string };
      if (j.detail) detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch {
      // ignore
    }
    throw new Error(`${r.status} ${r.statusText}: ${detail}`);
  }
  return (await r.json()) as T;
}
