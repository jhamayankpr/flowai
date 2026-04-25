import * as React from "react";
import { cn } from "@/components/ui/utils";

export const Badge: React.FC<React.HTMLAttributes<HTMLSpanElement> & { variant?: "default" | "success" | "warning" | "error" }> = ({
  className,
  variant = "default",
  ...p
}) => (
  <span
    className={cn(
      "inline-flex items-center rounded-md border border-border px-2 py-0.5 text-xs font-medium",
      variant === "default" && "bg-muted",
      variant === "success" && "border-emerald-800 bg-emerald-950 text-emerald-100",
      variant === "warning" && "border-amber-800 bg-amber-950 text-amber-100",
      variant === "error" && "border-rose-800 bg-rose-950 text-rose-100",
      className
    )}
    {...p}
  />
);
