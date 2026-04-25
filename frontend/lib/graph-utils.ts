import type { Edge } from "reactflow";

/**
 * If there is already a path from target → source, adding source → target creates a cycle.
 */
export function newEdgeWouldCycle(
  source: string,
  target: string,
  edges: Edge[]
): boolean {
  const adj = new Map<string, string[]>();
  for (const e of edges) {
    adj.set(e.source, [...(adj.get(e.source) ?? []), e.target]);
  }
  const stack: string[] = [target];
  const seen = new Set<string>();
  while (stack.length > 0) {
    const n = stack.pop()!;
    if (n === source) return true;
    if (seen.has(n)) continue;
    seen.add(n);
    for (const x of adj.get(n) ?? []) {
      if (!seen.has(x)) stack.push(x);
    }
  }
  return false;
}

export function hasCycle(
  source: string,
  target: string,
  edges: Edge[],
  _maxNodes: number
): boolean {
  return newEdgeWouldCycle(source, target, edges);
}

export function wouldCreateCycle(
  s: string,
  t: string,
  edges: Edge[]
): boolean {
  return newEdgeWouldCycle(s, t, edges);
}
