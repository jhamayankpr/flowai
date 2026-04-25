import * as React from "react";
import { cn } from "@/components/ui/utils";

export const Card: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn("rounded-xl border border-border bg-card text-card-foreground shadow", className)} {...p} />
);

export const CardHeader: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn("flex flex-col space-y-1.5 p-4", className)} {...p} />
);

export const CardTitle: React.FC<React.HTMLAttributes<HTMLHeadingElement>> = ({ className, ...p }) => (
  <h2 className={cn("text-lg font-semibold leading-none tracking-tight", className)} {...p} />
);

export const CardContent: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ className, ...p }) => (
  <div className={cn("p-4 pt-0", className)} {...p} />
);
