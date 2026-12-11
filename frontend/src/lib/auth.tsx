"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, homeFor, refreshSession, setToken, type User } from "./api";

interface AuthState {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (body: Record<string, unknown>) => Promise<User>;
  acceptInvite: (token: string, password: string) => Promise<User>;
  logout: () => Promise<void>;
  reload: () => Promise<void>;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const qc = useQueryClient();

  useEffect(() => {
    // Restore the session from the httpOnly refresh cookie.
    refreshSession()
      .then((d) => setUser(d?.user ?? null))
      .finally(() => setLoading(false));
  }, []);

  const accept = useCallback((d: { access_token: string; user: User }) => {
    setToken(d.access_token);
    setUser(d.user);
    return d.user;
  }, []);

  const value = useMemo<AuthState>(
    () => ({
      user,
      loading,
      login: async (email, password) => accept(await api.post("/auth/login", { email, password })),
      register: async (body) => accept(await api.post("/auth/register", body)),
      acceptInvite: async (token, password) => accept(await api.post("/auth/accept-invite", { token, password })),
      logout: async () => {
        try {
          await api.post("/auth/logout");
        } finally {
          // Also end the practice-area (InterviewForge, /forge) session so the next person on this browser can't open it.
          await fetch("/forge/api/auth/logout", { method: "POST", headers: { "x-requested-with": "interviewforge" }, credentials: "same-origin" }).catch(() => undefined);
          setToken(null);
          setUser(null);
          qc.clear();
        }
      },
      reload: async () => setUser(await api.get<User>("/auth/me")),
    }),
    [user, loading, accept, qc],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}

/** Guard a portal: redirects to login when signed out, or to the user's own portal on a role mismatch. */
export function useRequireRole(roles: User["role"][]) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const allowed = !!user && (roles.includes(user.role) || user.role === "super_admin");
  useEffect(() => {
    if (loading) return;
    if (!user) router.replace(`/login?next=${encodeURIComponent(window.location.pathname)}`);
    else if (!allowed) router.replace(homeFor(user.role));
  }, [loading, user, allowed, router]);
  return { user, ready: !loading && allowed };
}
