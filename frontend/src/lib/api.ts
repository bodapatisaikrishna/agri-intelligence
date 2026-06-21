// Typed client for the FastAPI backend. Base URL comes from VITE_API_BASE in
// dev; in production the SPA is served by FastAPI so the base is the same origin.
const BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T = any>(
  path: string,
  opts: { method?: string; body?: unknown; query?: Record<string, any> } = {},
): Promise<T> {
  let url = BASE + path;
  if (opts.query) {
    const q = new URLSearchParams();
    Object.entries(opts.query).forEach(([k, v]) => {
      if (v !== undefined && v !== null) q.append(k, String(v));
    });
    url += "?" + q.toString();
  }
  const res = await fetch(url, {
    method: opts.method ?? "GET",
    headers: opts.body ? { "Content-Type": "application/json" } : undefined,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError((data && (data.detail as string)) || `HTTP ${res.status}`, res.status);
  }
  return data as T;
}

export const api = {
  get: <T = any>(path: string, query?: Record<string, any>) => request<T>(path, { query }),
  post: <T = any>(path: string, body?: unknown, query?: Record<string, any>) =>
    request<T>(path, { method: "POST", body, query }),

  // multipart upload (disease image)
  async upload<T = any>(path: string, file: File, query?: Record<string, any>): Promise<T> {
    let url = BASE + path;
    if (query) {
      const q = new URLSearchParams();
      Object.entries(query).forEach(([k, v]) => q.append(k, String(v)));
      url += "?" + q.toString();
    }
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(url, { method: "POST", body: fd });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError((data && data.detail) || `HTTP ${res.status}`, res.status);
    return data as T;
  },
};

export const API_BASE = BASE;
