"use client";
import * as RS from "@radix-ui/react-select";
import { Check, ChevronDown, ChevronUp } from "lucide-react";
import { forwardRef, type ReactNode } from "react";
import { cn } from "@/lib/utils";

export const Select = RS.Root;
export const SelectValue = RS.Value;

export const SelectTrigger = forwardRef<
  HTMLButtonElement,
  RS.SelectTriggerProps & { className?: string }
>(function SelectTrigger({ className, children, ...props }, ref) {
  return (
    <RS.Trigger
      ref={ref}
      className={cn(
        "border-border bg-surface flex h-10 w-full items-center justify-between gap-2 rounded-md border px-3 text-sm",
        "focus-visible:ring-accent focus-visible:ring-2 focus-visible:outline-none",
        className,
      )}
      {...props}
    >
      {children}
      <RS.Icon>
        <ChevronDown className="h-4 w-4 opacity-60" />
      </RS.Icon>
    </RS.Trigger>
  );
});

export function SelectContent({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <RS.Portal>
      <RS.Content
        className={cn(
          "border-border bg-surface z-50 overflow-hidden rounded-md border shadow-lg",
          // Cap height to the viewport space Radix exposes via this CSS var.
          // The Viewport inside scrolls when content overflows. min-w pins the
          // popover to at least the trigger's width.
          "max-h-[var(--radix-select-content-available-height)]",
          "min-w-[var(--radix-select-trigger-width)]",
          className,
        )}
        position="popper"
        sideOffset={4}
      >
        <RS.ScrollUpButton className="text-text-muted bg-surface flex h-6 cursor-default items-center justify-center">
          <ChevronUp className="h-4 w-4" />
        </RS.ScrollUpButton>
        <RS.Viewport className="max-h-[18rem] overflow-y-auto p-1">{children}</RS.Viewport>
        <RS.ScrollDownButton className="text-text-muted bg-surface flex h-6 cursor-default items-center justify-center">
          <ChevronDown className="h-4 w-4" />
        </RS.ScrollDownButton>
      </RS.Content>
    </RS.Portal>
  );
}

export const SelectItem = forwardRef<HTMLDivElement, RS.SelectItemProps>(function SelectItem(
  { className, children, ...props },
  ref,
) {
  return (
    <RS.Item
      ref={ref}
      className={cn(
        "relative flex h-9 cursor-pointer items-center rounded-sm pr-3 pl-8 text-sm select-none",
        "data-[highlighted]:bg-surface-2 data-[highlighted]:outline-none",
        className,
      )}
      {...props}
    >
      <span className="absolute left-2 inline-flex h-4 w-4 items-center justify-center">
        <RS.ItemIndicator>
          <Check className="h-4 w-4" />
        </RS.ItemIndicator>
      </span>
      <RS.ItemText>{children}</RS.ItemText>
    </RS.Item>
  );
});
