"use client";

import { useParams } from "next/navigation";
import { RunDashboard } from "@/components/runs/RunDashboard";

export default function RunDetailPage() {
  const p = useParams();
  return <RunDashboard runId={String(p.id)} />;
}
