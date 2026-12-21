/**
 * Platforma egasi paneli (/admin) uchun alohida API klienti.
 * Do'kon sessiyasidan mustaqil: o'z tokeni va o'z refresh cookie'si (/api/v1/saas/admin/auth/).
 */
import type { components } from "@/api/schema";
import { ApiError, type RequestOptions } from "@/lib/api";

type S = components["schemas"];
export type AdminMe = S["AdminMe"];
export type AdminOverview = S["AdminOverview"];
export type AdminTenant = S["AdminTenant"];
export type AdminTenantDetail = S["AdminTenantDetail"];
export type AdminPayment = S["Payment"];
export type AdminAi = S["AiResult"];

const BASE = "/api/v1/saas/admin";
let token: string | null = null;
let refreshing: Promise<string | null> | null = null;

export function setAdminToken(value: string | null) {
  token = value;
}

export async function adminRefresh(): Promise<string | null> {
  refreshing ??= fetch(`${BASE}/auth/refresh/`, { method: "POST", credentials: "include" })
    .then(async (res) => (res.ok ? ((await res.json()) as { access: string }).access : null))
    .catch(() => null)
    .finally(() => {
      refreshing = null;
    });
  token = await refreshing;
  return token;
}

export async function adminApi<T>(path: string, opts: RequestOptions = {}, retry = true): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (opts.body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  let url = `${BASE}${path}`;
  if (opts.query) {
    const q = new URLSearchParams();
    for (const [k, v] of Object.entries(opts.query)) if (v !== undefined && v !== null && v !== "") q.set(k, String(v));
    if (q.toString()) url += `?${q}`;
  }
  let res: Response;
  try {
    res = await fetch(url, {
      method: opts.method ?? "GET",
      headers,
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
      credentials: "include",
    });
  } catch {
    throw new ApiError(0, "network_error", "Internet aloqasi yo'q");
  }
  if (res.status === 401 && retry && (await adminRefresh())) return adminApi<T>(path, opts, false);
  if (!res.ok) {
    try {
      const body = (await res.json()) as { error: { code: string; message: string } };
      throw new ApiError(res.status, body.error.code, body.error.message);
    } catch (e) {
      if (e instanceof ApiError) throw e;
      throw new ApiError(res.status, "error", "Server xatosi");
    }
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}
