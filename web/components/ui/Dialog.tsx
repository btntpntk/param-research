"use client";
import * as RD from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Dialog = RD.Root;
export const DialogTrigger = RD.Trigger;

export function DialogContent({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <RD.Portal>
      <RD.Overlay className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm" />
      <RD.Content
        className={cn(
          "border-border bg-surface fixed top-1/2 left-1/2 z-50 w-full max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-lg border p-6 shadow-xl",
          className,
        )}
      >
        {children}
        <RD.Close className="text-text-muted hover:bg-surface-2 absolute top-4 right-4 rounded-md p-1">
          <X className="h-4 w-4" />
        </RD.Close>
      </RD.Content>
    </RD.Portal>
  );
}

export const DialogTitle = RD.Title;
export const DialogDescription = RD.Description;
