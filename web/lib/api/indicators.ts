import { apiFetch } from "./client";
import { IndicatorSpec } from "./types";
import { z } from "zod";

const ListResponse = z.object({ indicators: z.array(IndicatorSpec) });

export const listIndicators = () => apiFetch<unknown>("/indicators").then(ListResponse.parse);

export const getIndicator = (name: string) =>
  apiFetch<{ name: string; source: string | null }>(`/indicators/${encodeURIComponent(name)}`);

export const putIndicator = (name: string, source: string) =>
  apiFetch<{ name: string; smoke_seconds: number }>(`/indicators/${encodeURIComponent(name)}`, {
    method: "PUT",
    json: { source },
  });

export const deleteIndicator = (name: string) =>
  apiFetch<{ ok: boolean }>(`/indicators/${encodeURIComponent(name)}`, { method: "DELETE" });
