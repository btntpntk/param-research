import { AlertTriangle, Info } from "lucide-react";
import { type ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "info" | "warning";

const styles: Record<Tone, string> = {
  info: "bg-surface-2 text-text border-border",
  warning: "bg-warning/15 text-text border-warning/50",
};

export function Banner({
  tone = "info",
  children,
  className,
}: {
  tone?: Tone;
  children: ReactNode;
  className?: string;
}) {
  const Icon = tone === "warning" ? AlertTriangle : Info;
  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-md border p-3 text-sm",
        styles[tone],
        className,
      )}
    >
      <Icon className="mt-0.5 h-4 w-4 flex-shrink-0" />
      <div>{children}</div>
    </div>
  );
}
