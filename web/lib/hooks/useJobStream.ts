"use client";
import { useEffect, useReducer } from "react";

export type Cell = {
  combo_id: number;
  params: Record<string, number>;
  kpis: Record<string, number | null>;
};

export type StreamState = {
  status: "idle" | "running" | "done" | "error" | "cancelled";
  total: number;
  completed: number;
  cells: Cell[];
  error?: string;
};

type Action =
  | { kind: "started"; total: number }
  | { kind: "cell"; cell: Cell }
  | { kind: "progress"; completed: number }
  | { kind: "done" }
  | { kind: "error"; message: string };

function reducer(s: StreamState, a: Action): StreamState {
  switch (a.kind) {
    case "started":
      return { ...s, status: "running", total: a.total, completed: 0, cells: [] };
    case "cell":
      return { ...s, completed: s.completed + 1, cells: [...s.cells, a.cell] };
    case "progress":
      return { ...s, completed: a.completed };
    case "done":
      return { ...s, status: "done" };
    case "error":
      return { ...s, status: "error", error: a.message };
  }
}

const initial: StreamState = { status: "idle", total: 0, completed: 0, cells: [] };

export function useJobStream(jobId: string | null): StreamState {
  const [state, dispatch] = useReducer(reducer, initial);
  useEffect(() => {
    if (!jobId) return;
    const es = new EventSource(`/api/jobs/${encodeURIComponent(jobId)}/stream`);
    es.addEventListener("started", (e) => {
      const data = JSON.parse((e as MessageEvent).data) as { total_combos: number };
      dispatch({ kind: "started", total: data.total_combos });
    });
    es.addEventListener("cell", (e) => {
      const cell = JSON.parse((e as MessageEvent).data) as Cell;
      dispatch({ kind: "cell", cell });
    });
    es.addEventListener("progress", (e) => {
      const data = JSON.parse((e as MessageEvent).data) as { done: number };
      dispatch({ kind: "progress", completed: data.done });
    });
    es.addEventListener("done", () => {
      dispatch({ kind: "done" });
      es.close();
    });
    es.addEventListener("error", (e) => {
      let msg = "stream error";
      try {
        msg = JSON.parse((e as MessageEvent).data).message ?? msg;
      } catch {
        /* network error */
      }
      dispatch({ kind: "error", message: msg });
      es.close();
    });
    return () => es.close();
  }, [jobId]);
  return state;
}
