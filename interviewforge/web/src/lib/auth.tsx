import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "./api";
import type { Goal, User } from "./types";
import { setLang } from "./i18n";

interface AuthState {
  user: User | null;
  loading: boolean;
  googleClientId: string | null;
  goal: Goal | null;
  goals: Goal[];
  refresh: () => Promise<void>;
  refreshGoals: () => Promise<void>;
  setUser: (u: User | null) => void;
  logout: () => Promise<void>;
}

const Ctx = createContext<AuthState>(null as any);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [googleClientId, setGoogle] = useState<string | null>(null);
  const [goals, setGoals] = useState<Goal[]>([]);

  const refreshGoals = useCallback(async () => {
    try {
      setGoals((await api<{ goals: Goal[] }>("/goals")).goals);
    } catch {
      setGoals([]);
    }
  }, []);

  const refresh = useCallback(async () => {
    try {
      const r = await api<{ user: User | null; google_client_id: string | null }>("/auth/me");
      setUser(r.user);
      setGoogle(r.google_client_id);
      if (r.user) {
        setLang(r.user.language);
        await refreshGoals();
      }
    } catch {
      /* offline: keep whatever we had */
    } finally {
      setLoading(false);
    }
  }, [refreshGoals]);

  useEffect(() => {
    refresh();
    const onUnauth = () => setUser(null);
    window.addEventListener("if:unauthenticated", onUnauth);
    return () => window.removeEventListener("if:unauthenticated", onUnauth);
  }, [refresh]);

  const logout = async () => {
    await api("/auth/logout", { method: "POST", body: {} }).catch(() => {});
    setUser(null);
    setGoals([]);
  };

  const goal = goals.find((g) => g.is_active) ?? goals[0] ?? null;
  return <Ctx.Provider value={{ user, loading, googleClientId, goal, goals, refresh, refreshGoals, setUser, logout }}>{children}</Ctx.Provider>;
}
