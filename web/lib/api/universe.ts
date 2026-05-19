import { apiFetch } from "./client";
import { DataStatus, Universe } from "./types";

export const getUniverse = () => apiFetch<unknown>("/universe").then(Universe.parse);
export const reloadUniverse = () =>
  apiFetch<{ ok: boolean }>("/universe/reload", { method: "POST", json: {} });
export const getDataStatus = () => apiFetch<unknown>("/data/status").then(DataStatus.parse);
export const refreshData = () =>
  apiFetch<{ ok: boolean }>("/data/refresh", { method: "POST", json: {} });
