"use client";

import Link from "next/link";
import { signOut, useSession } from "next-auth/react";
import { Button } from "@/components/ui/button";

export function AppNav() {
  const { data } = useSession();
  return (
    <header className="border-b border-border bg-card/40">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
        <Link href="/dashboard" className="text-lg font-semibold text-primary">
          FlowAI
        </Link>
        <nav className="flex flex-1 items-center justify-end gap-3 text-sm">
          <Link className="text-muted-foreground hover:text-foreground" href="/workflows">
            Workflows
          </Link>
          <Link className="text-muted-foreground hover:text-foreground" href="/runs">
            Runs
          </Link>
          {data?.user && (
            <span className="hidden text-muted-foreground sm:inline">{data.user.name}</span>
          )}
          <Button type="button" variant="outline" size="sm" onClick={() => signOut({ callbackUrl: "/login" })}>
            Sign out
          </Button>
        </nav>
      </div>
    </header>
  );
}
