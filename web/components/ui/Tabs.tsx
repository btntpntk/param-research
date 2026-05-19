"use client";
import * as RT from "@radix-ui/react-tabs";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Tabs = RT.Root;

export function TabsList({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <RT.List
      className={cn(
        "bg-surface-2 text-text-muted inline-flex h-10 items-center justify-center rounded-md p-1",
        className,
      )}
    >
      {children}
    </RT.List>
  );
}

export function TabsTrigger({ value, children }: { value: string; children: ReactNode }) {
  return (
    <RT.Trigger
      value={value}
      className="data-[state=active]:bg-surface data-[state=active]:text-text inline-flex items-center justify-center rounded-sm px-3 py-1.5 text-sm font-medium whitespace-nowrap data-[state=active]:shadow-sm"
    >
      {children}
    </RT.Trigger>
  );
}

export function TabsContent({ value, children }: { value: string; children: ReactNode }) {
  return (
    <RT.Content value={value} className="mt-4 focus-visible:outline-none">
      {children}
    </RT.Content>
  );
}
