"use client";

import clsx from "clsx";
import { Bell, LogOut, Menu, Monitor, Moon, Sun, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useTheme } from "next-themes";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { useRealtimeStatus } from "@/lib/realtime";
import { navFor } from "./nav";

function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2 px-1 font-semibold tracking-tight text-ink">
      <span className="grid size-6 place-items-center rounded bg-accent text-[11px] font-bold text-accent-ink">TP</span>
      TalentPilot
    </Link>
  );
}

function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const order = ["light", "dark", "system"] as const;
  const next = order[(order.indexOf((theme as (typeof order)[number]) ?? "system") + 1) % 3];
  const Icon = !mounted ? Monitor : theme === "dark" ? Moon : theme === "light" ? Sun : Monitor;
  return (
    <button
      className="rounded-md p-2 text-ink-3 hover:bg-surface-2 hover:text-ink"
      onClick={() => setTheme(next)}
      aria-label={`Theme: ${mounted ? theme : "system"}. Switch to ${next}`}
      title={`Theme: ${mounted ? theme : "system"}`}
    >
      <Icon className="size-4" />
    </button>
  );
}

function NotificationBell() {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const unread = useApi<{ unread: number }>("/notifications/unread-count", undefined, { refetchInterval: 60_000 });
  const list = useApi<any>(open ? "/notifications" : null, { size: 8 });
  const readAll = useAction(() => api.post("/notifications/read-all"), { invalidate: ["/notifications", "/notifications/unread-count"] });
  const readOne = useAction((id: string) => api.post(`/notifications/${id}/read`), { invalidate: ["/notifications", "/notifications/unread-count"] });
  const status = useRealtimeStatus();

  useEffect(() => {
    const h = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);

  const n = unread.data?.unread ?? 0;
  return (
    <div className="relative" ref={ref}>
      <button
        className="relative rounded-md p-2 text-ink-3 hover:bg-surface-2 hover:text-ink"
        onClick={() => setOpen((o) => !o)}
        aria-label={`Notifications, ${n} unread`}
        aria-expanded={open}
      >
        <Bell className="size-4" />
        {n > 0 && <span className="num absolute -top-0.5 -right-0.5 min-w-4 rounded-full bg-bad px-1 text-center text-[10px] leading-4 font-semibold text-white">{n > 99 ? "99+" : n}</span>}
      </button>
      {open && (
        <div className="absolute right-0 z-40 mt-2 w-[22rem] max-w-[calc(100vw-1rem)] overflow-hidden rounded-lg border border-line bg-surface shadow-xl">
          <div className="flex items-center justify-between border-b border-line px-3 py-2">
            <span className="text-sm font-medium">Notifications</span>
            <span className="flex items-center gap-3 text-xs">
              <span className={clsx("flex items-center gap-1", status === "live" ? "text-ok" : "text-ink-3")} title="Realtime connection">
                <span className={clsx("size-1.5 rounded-full", status === "live" ? "bg-ok" : "bg-ink-3")} />
                {status === "live" ? "Live" : status === "connecting" ? "Connecting" : "Offline"}
              </span>
              {n > 0 && <button className="text-accent hover:underline" onClick={() => readAll.mutate()}>Mark all read</button>}
            </span>
          </div>
          <ul className="max-h-96 overflow-y-auto">
            {list.isLoading && <li className="px-3 py-6 text-center text-sm text-ink-3">Loading…</li>}
            {list.data?.items?.length === 0 && <li className="px-3 py-6 text-center text-sm text-ink-3">You&apos;re all caught up.</li>}
            {list.data?.items?.map((x: any) => (
              <li key={x.id}>
                <button
                  className={clsx("block w-full border-b border-line px-3 py-2.5 text-left hover:bg-surface-2", !x.read_at && "border-l-2 border-l-accent")}
                  onClick={() => {
                    if (!x.read_at) readOne.mutate(x.id);
                    setOpen(false);
                    if (x.data?.link) router.push(x.data.link);
                  }}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className={clsx("text-sm", x.read_at ? "text-ink-2" : "font-medium text-ink")}>{x.title}</span>
                    <span className="shrink-0 text-[11px] text-ink-3">{timeAgo(x.created_at)}</span>
                  </div>
                  {x.body && <p className="mt-0.5 line-clamp-2 text-xs text-ink-3">{x.body}</p>}
                </button>
              </li>
            ))}
          </ul>
          <Link href="/notifications" onClick={() => setOpen(false)} className="block px-3 py-2 text-center text-xs text-accent hover:bg-surface-2">View all notifications</Link>
        </div>
      )}
    </div>
  );
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user } = useAuth();
  const path = usePathname();
  if (!user) return null;
  const groups = navFor(user.role);
  const roots = new Set(["/student", "/agency", "/employer", "/admin"]);
  return (
    <nav className="flex h-full flex-col gap-4 overflow-y-auto px-3 py-4" aria-label="Main">
      {groups.map((g, i) => (
        <div key={i}>
          {g.label && <div className="mb-1 px-2 text-[11px] font-medium tracking-wide text-ink-3 uppercase">{g.label}</div>}
          <ul className="space-y-0.5">
            {g.items.map((it) => {
              const active = roots.has(it.href) ? path === it.href : path === it.href || path.startsWith(it.href + "/");
              return (
                <li key={it.href}>
                  <Link
                    href={it.href}
                    onClick={onNavigate}
                    aria-current={active ? "page" : undefined}
                    className={clsx(
                      "flex items-center gap-2.5 rounded-md px-2 py-1.5 text-sm",
                      active ? "bg-accent-soft font-medium text-accent" : "text-ink-2 hover:bg-surface-2 hover:text-ink",
                    )}
                  >
                    <it.icon className="size-4 shrink-0" aria-hidden />
                    {it.label}
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}

const ROLE_LABEL: Record<string, string> = { student: "Student", agency_admin: "Agency admin", recruiter: "Recruiter", employer: "Employer", super_admin: "Super admin" };

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [drawer, setDrawer] = useState(false);
  const path = usePathname();
  useEffect(() => setDrawer(false), [path]);

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15rem_1fr]">
      <aside className="sticky top-0 hidden h-screen border-r border-line bg-surface lg:flex lg:flex-col">
        <div className="flex h-14 items-center border-b border-line px-4"><Logo /></div>
        <div className="min-h-0 flex-1"><Sidebar /></div>
        {user && (
          <div className="border-t border-line px-4 py-3 text-xs">
            <div className="truncate font-medium text-ink">{user.full_name}</div>
            <div className="truncate text-ink-3">{ROLE_LABEL[user.role]} · {user.org_kind === "personal" ? user.email : user.org_name}</div>
          </div>
        )}
      </aside>

      {drawer && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="absolute inset-0 bg-[var(--overlay)]" onClick={() => setDrawer(false)} />
          <div className="absolute inset-y-0 left-0 flex w-72 flex-col border-r border-line bg-surface">
            <div className="flex h-14 items-center justify-between border-b border-line px-4">
              <Logo />
              <button className="rounded p-1.5 text-ink-3 hover:bg-surface-2" onClick={() => setDrawer(false)} aria-label="Close navigation"><X className="size-4" /></button>
            </div>
            <Sidebar onNavigate={() => setDrawer(false)} />
          </div>
        </div>
      )}

      <div className="min-w-0">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-line bg-bg/90 px-4 backdrop-blur lg:px-8">
          <div className="flex items-center gap-2 lg:hidden">
            <button className="rounded-md p-2 text-ink-2 hover:bg-surface-2" onClick={() => setDrawer(true)} aria-label="Open navigation"><Menu className="size-5" /></button>
            <Logo />
          </div>
          <div className="hidden text-sm text-ink-3 lg:block">{user?.org_kind !== "personal" ? user?.org_name : null}</div>
          <div className="flex items-center gap-1">
            <NotificationBell />
            <ThemeToggle />
            <button
              className="flex items-center gap-1.5 rounded-md p-2 text-sm text-ink-3 hover:bg-surface-2 hover:text-ink"
              onClick={async () => {
                await logout();
                router.replace("/login");
              }}
              aria-label="Sign out"
            >
              <LogOut className="size-4" /> <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </header>
        <main className="mx-auto max-w-[1280px] px-4 py-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
