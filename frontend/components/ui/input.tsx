import * as React from "react";
import { cn } from "@/components/ui/utils";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...p }, ref) => (
    <input
      type={type}
      className={cn(
        "flex h-9 w-full rounded-md border border-input bg-background px-3 py-1 text-sm shadow-sm focus-visible:outline focus-visible:outline-2 focus-visible:ring-ring",
        className
      )}
      ref={ref}
      {...p}
    />
  )
);
Input.displayName = "Input";
