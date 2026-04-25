"use client";

import { signIn } from "next-auth/react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function LoginPage() {
  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-md border-border">
        <CardHeader>
          <CardTitle>FlowAI</CardTitle>
          <p className="text-sm text-muted-foreground">
            Sign in with GitHub to build and run distributed agent workflows.
          </p>
        </CardHeader>
        <CardContent>
          <Button
            className="w-full"
            type="button"
            onClick={() => signIn("github", { callbackUrl: "/dashboard" })}
          >
            Continue with GitHub
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
