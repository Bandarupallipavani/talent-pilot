"use client";

import { useMutation, useQuery, useQueryClient, type UseQueryOptions } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "./api";

type Params = Parameters<typeof api.get>[1];

/** GET with caching. Query key = [path, params] so invalidating [path] refreshes every variant. */
export function useApi<T = any>(path: string | null, params?: Params, opts?: Partial<UseQueryOptions<T>>) {
  return useQuery<T>({
    queryKey: params ? [path, params] : [path],
    queryFn: () => api.get<T>(path as string, params),
    enabled: !!path && (opts?.enabled ?? true),
    ...opts,
  } as UseQueryOptions<T>);
}

/**
 * A user action against the API: shows a success/error toast and refreshes the given query paths.
 * Errors from the server are surfaced verbatim (they are written for end users).
 */
export function useAction<V = void, R = any>(
  fn: (vars: V) => Promise<R>,
  { invalidate = [], success, onSuccess }: { invalidate?: string[]; success?: string | ((r: R) => string | null); onSuccess?: (r: R, v: V) => void } = {},
) {
  const qc = useQueryClient();
  return useMutation<R, ApiError, V>({
    mutationFn: fn,
    onSuccess: (r, v) => {
      invalidate.forEach((k) => qc.invalidateQueries({ queryKey: [k] }));
      const msg = typeof success === "function" ? success(r) : success;
      if (msg) toast.success(msg);
      onSuccess?.(r, v);
    },
    onError: (e) => toast.error(e.message || "Something went wrong"),
  });
}

/** Poll a workflow run until it settles. */
export function useWorkflow(id: string | null | undefined) {
  return useApi<any>(id ? `/workflows/${id}` : null, undefined, {
    refetchInterval: (q: any) => {
      const s = q.state.data?.status;
      return !s || s === "queued" || s === "running" ? 1500 : false;
    },
  } as any);
}
