import { apiFetch } from "./client";
import { Strategy, StoredStrategy } from "./types";
import { z } from "zod";

const ListResponse = z.object({ strategies: z.array(StoredStrategy) });

export const listStrategies = () => apiFetch<unknown>("/strategies").then(ListResponse.parse);
export const getStrategy = (id: string) =>
  apiFetch<unknown>(`/strategies/${encodeURIComponent(id)}`).then(StoredStrategy.parse);
export const putStrategy = (id: string, body: Strategy) =>
  apiFetch<{ ok: boolean; id: string }>(`/strategies/${encodeURIComponent(id)}`, {
    method: "PUT",
    json: body,
  });
export const deleteStrategy = (id: string) =>
  apiFetch<{ ok: boolean }>(`/strategies/${encodeURIComponent(id)}`, { method: "DELETE" });
