export type ApiError = {
  status: number;
  code: string;
  message: string;
  details?: Record<string, unknown>;
};

async function parseError(res: Response): Promise<ApiError> {
  let body: unknown;
  try {
    body = await res.json();
  } catch {
    body = null;
  }
  const err = (
    body as {
      error?: {
        code?: string;
        message?: string;
        details?: Record<string, unknown>;
      };
    } | null
  )?.error;
  return {
    status: res.status,
    code: err?.code ?? "HTTP_ERROR",
    message: err?.message ?? res.statusText,
    details: err?.details,
  };
}

export async function apiFetch<T>(
  path: string,
  init?: RequestInit & { json?: unknown },
): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.json !== undefined) headers.set("Content-Type", "application/json");
  const res = await fetch(`/api${path}`, {
    ...init,
    headers,
    body: init?.json !== undefined ? JSON.stringify(init.json) : init?.body,
  });
  if (!res.ok) throw await parseError(res);
  if (res.status === 204) return undefined as T;
  const ct = res.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) return (await res.json()) as T;
  if (ct.includes("application/octet-stream")) return (await res.arrayBuffer()) as T;
  return (await res.text()) as T;
}
