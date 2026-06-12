import { useAuth } from "@/store/auth";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function authHeaders(): Record<string, string> {
  const token = useAuth.getState().token;
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseError(res: Response): Promise<ApiError> {
  let detail = res.statusText;
  try {
    const body = await res.json();
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail)) detail = body.detail[0]?.msg ?? detail;
  } catch {
    /* non-JSON error body */
  }
  if (res.status === 401) useAuth.getState().logout();
  return new ApiError(res.status, detail);
}

export async function api<T>(
  path: string,
  options: { method?: string; body?: unknown } = {},
): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) throw await parseError(res);
  return (await res.json()) as T;
}

export interface StreamHandlers {
  onDelta: (text: string) => void;
  onComplete: (payload: Record<string, unknown>) => void;
  onError: (message: string) => void;
}

/** POST that consumes a server-sent-event stream (fetch reader — EventSource can't POST). */
export async function streamSSE(
  path: string,
  body: unknown,
  handlers: StreamHandlers,
): Promise<void> {
  const res = await fetch(`${API_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(body),
  });
  if (!res.ok || !res.body) {
    const err = await parseError(res);
    handlers.onError(err.message);
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let sep: number;
      while ((sep = buffer.indexOf("\n\n")) !== -1) {
        const chunk = buffer.slice(0, sep);
        buffer = buffer.slice(sep + 2);
        for (const line of chunk.split("\n")) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6);
          if (data === "[DONE]") return;
          let event: Record<string, unknown>;
          try {
            event = JSON.parse(data);
          } catch {
            continue;
          }
          if (event.type === "delta") handlers.onDelta(event.text as string);
          else if (event.type === "complete") handlers.onComplete(event);
          else if (event.type === "error") handlers.onError(event.detail as string);
        }
      }
    }
  } catch (err) {
    handlers.onError(err instanceof Error ? err.message : "Stream interrupted");
  }
}
