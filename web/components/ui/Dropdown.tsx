"use client";
import * as RM from "@radix-ui/react-dropdown-menu";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Dropdown = RM.Root;
export const DropdownTrigger = RM.Trigger;

export function DropdownContent({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <RM.Portal>
      <RM.Content
        sideOffset={4}
        className={cn(
          "border-border bg-surface z-50 min-w-[10rem] rounded-md border p-1 shadow-lg",
          // Cap to viewport space and scroll if the menu is taller than the
          // available area. Radix exposes the available height via this CSS var.
          "max-h-[var(--radix-dropdown-menu-content-available-height)] overflow-y-auto",
          className,
        )}
      >
        {children}
      </RM.Content>
    </RM.Portal>
  );
}

export function DropdownItem({
  children,
  onSelect,
}: {
  children: ReactNode;
  onSelect?: () => void;
}) {
  return (
    <RM.Item
      onSelect={onSelect}
      className="data-[highlighted]:bg-surface-2 flex h-9 cursor-pointer items-center rounded-sm px-3 text-sm select-none data-[highlighted]:outline-none"
    >
      {children}
    </RM.Item>
  );
}
