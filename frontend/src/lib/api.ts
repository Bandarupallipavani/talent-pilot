import { toast } from "sonner";
/**
 * API client. The access token is kept only in memory; the refresh token is an httpOnly cookie that the browser sends
 * to /api/auth/* automatically. On a 401 we refresh once (single-flight) and retry.
 */
export class ApiError extends Error {
  constructor(public status: number, message: string, public body?: unknown) {
    super(message);
  }
}

let accessToken: string | null = null;
let refreshing: Promise<boolean> | null = null;
const listeners = new Set<(t: string | null) => void>();

export function getToken() {
  return accessToken;
}
export function setToken(t: string | null) {
  accessToken = t;
  listeners.forEach((l) => l(t));
}
export function onTokenChange(l: (t: string | null) => void) {
  listeners.add(l);
  return () => listeners.delete(l);
}

export async function refreshSession(): Promise<{ access_token: string; user: User } | null> {
  const r = await fetch("/api/auth/refresh", { method: "POST", credentials: "same-origin" });
  if (!r.ok) {
    setToken(null);
    return null;
  }
  const data = await r.json();
  setToken(data.access_token);
  return data;
}

async function refreshOnce(): Promise<boolean> {
  if (!refreshing) {
    refreshing = refreshSession()
      .then((d) => !!d)
      .finally(() => {
        refreshing = null;
      });
  }
  return refreshing;
}

type Params = Record<string, string | number | boolean | null | undefined | string[]>;

export function qs(params?: Params) {
  if (!params) return "";
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v === undefined || v === null || v === "") continue;
    if (Array.isArray(v)) v.forEach((x) => sp.append(k, x));
    else sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

function detailMessage(body: unknown, status: number): string {
  if (body && typeof body === "object" && "detail" in body) {
    const d = (body as { detail: unknown }).detail;
    if (typeof d === "string") return d;
    if (Array.isArray(d))
      return d
        .map((e: { loc?: string[]; msg?: string }) => `${(e.loc || []).slice(1).join(".")}: ${e.msg}`)
        .join("; ");
  }
  if (status === 429) return "Too many requests — please wait a moment.";
  if (status >= 500) return "The server hit an error. Please try again.";
  return `Request failed (${status})`;
}

async function raw(path: string, init: RequestInit = {}, retry = true): Promise<Response> {
  const headers = new Headers(init.headers);
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const r = await fetch(`/api${path}`, { ...init, headers, credentials: "same-origin" });
  if (r.status === 401 && retry && !path.startsWith("/auth/")) {
    if (await refreshOnce()) return raw(path, init, false);
  }
  return r;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const r = await raw(path, init);
  const ct = r.headers.get("content-type") || "";
  const body = ct.includes("application/json") ? await r.json() : await r.text();
  if (!r.ok) throw new ApiError(r.status, detailMessage(body, r.status), body);
  return body as T;
}

function json(method: string, body?: unknown): RequestInit {
  return body === undefined
    ? { method }
    : { method, body: JSON.stringify(body), headers: { "Content-Type": "application/json" } };
}

export const api = {
  get: <T = any>(path: string, params?: Params) => request<T>(path + qs(params)),
  post: <T = any>(path: string, body?: unknown) => request<T>(path, json("POST", body)),
  put: <T = any>(path: string, body?: unknown) => request<T>(path, json("PUT", body)),
  patch: <T = any>(path: string, body?: unknown) => request<T>(path, json("PATCH", body)),
  del: <T = any>(path: string, body?: unknown) => request<T>(path, json("DELETE", body)),
  upload: <T = any>(path: string, file: File, extra?: Record<string, string>) => {
    const fd = new FormData();
    fd.append("file", file);
    Object.entries(extra || {}).forEach(([k, v]) => fd.append(k, v));
    return request<T>(path, { method: "POST", body: fd });
  },
  /** Download an authenticated file and hand it to the browser. */
  download: async (path: string, params?: Params, fallbackName = "download"): Promise<boolean> => {
    const r = await raw(path + qs(params)).catch(() => null);
    if (!r || !r.ok) {
      const ct = r?.headers.get("content-type") || "";
      const body = r && ct.includes("json") ? await r.json().catch(() => undefined) : undefined;
      toast.error(r ? detailMessage(body, r.status) : "Network error — download failed");
      return false;
    }
    const blob = await r.blob();
    const cd = r.headers.get("content-disposition") || "";
    const name = /filename="?([^";]+)"?/.exec(cd)?.[1] || fallbackName;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
    return true;
  },
};

export type Role = "student" | "agency_admin" | "recruiter" | "employer" | "super_admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  org_id: string;
  org_name: string | null;
  org_kind: string | null;
  email_verified: boolean;
  notification_prefs: Record<string, any>;
  permissions: string[];
}

export interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

export function homeFor(role: Role): string {
  switch (role) {
    case "student":
      return "/student";
    case "agency_admin":
    case "recruiter":
      return "/agency";
    case "employer":
      return "/employer";
    case "super_admin":
      return "/admin";
  }
}
