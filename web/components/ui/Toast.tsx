"use client";
import * as RT from "@radix-ui/react-toast";
import { createContext, useCallback, useContext, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

type Tone = "info" | "success" | "error";
type Msg = { id: number; title: string; description?: string; tone: Tone };

const Ctx = createContext<(t: Omit<Msg, "id">) => void>(() => {});

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Msg[]>([]);
  const push = useCallback((t: Omit<Msg, "id">) => {
    setItems((prev) => [...prev, { ...t, id: Date.now() + Math.random() }]);
  }, []);
  return (
    <Ctx.Provider value={push}>
      <RT.Provider swipeDirection="right">
        {children}
        {items.map((m) => (
          <RT.Root
            key={m.id}
            onOpenChange={(open) => !open && setItems((p) => p.filter((x) => x.id !== m.id))}
            className={cn(
              "bg-surface rounded-md border p-3 shadow-lg",
              m.tone === "success" && "border-success/50",
              m.tone === "error" && "border-danger/50",
              m.tone === "info" && "border-border",
            )}
          >
            <RT.Title className="text-sm font-medium">{m.title}</RT.Title>
            {m.description && (
              <RT.Description className="text-text-muted mt-1 text-xs">
                {m.description}
              </RT.Description>
            )}
          </RT.Root>
        ))}
        <RT.Viewport className="fixed right-4 bottom-4 z-50 flex w-80 flex-col gap-2" />
      </RT.Provider>
    </Ctx.Provider>
  );
}

export const useToast = () => useContext(Ctx);
