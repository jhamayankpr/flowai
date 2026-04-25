import * as React from "react";
import * as Scroll from "@radix-ui/react-scroll-area";
import { cn } from "@/components/ui/utils";

export const ScrollArea: React.FC<React.ComponentProps<typeof Scroll.Root>> = ({ className, children, ...p }) => (
  <Scroll.Root className={cn("overflow-hidden", className)} {...p}>
    <Scroll.Viewport className="h-full w-full rounded-[inherit]">{children}</Scroll.Viewport>
    <Scroll.Scrollbar
      className="flex touch-none select-none bg-black/5 p-0.5"
      orientation="vertical"
    >
      <Scroll.Thumb className="relative flex-1 rounded-lg bg-zinc-500/30" />
    </Scroll.Scrollbar>
  </Scroll.Root>
);
