"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { useCallback, useEffect, useRef, useState } from "react";
import { Menu, Moon, Sun, X } from "lucide-react";

const SECTIONS = [
  { href: "#how", label: "How it works" },
  { href: "#features", label: "Features" },
  { href: "#portals", label: "Portals" },
  { href: "#rules", label: "Ground rules" },
];

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  // Until mounted the theme is unknown to the server, so render one fixed
  // state for both passes; otherwise the label hydrates with a mismatch.
  const dark = mounted && resolvedTheme === "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      aria-label={dark ? "Switch to light theme" : "Switch to dark theme"}
      className="btn-spring grid size-9 place-items-center rounded-lg border border-line bg-surface text-ink-2 hover:text-ink"
    >
      {dark ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </button>
  );
}

export default function PublicLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isLanding = pathname === "/";
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  const [pill, setPill] = useState<{ left: number; width: number; show: boolean }>({ left: 0, width: 0, show: false });
  const navRef = useRef<HTMLDivElement>(null);
  const activeRef = useRef<string | null>(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const moveTo = useCallback((el: HTMLElement | null) => {
    const wrap = navRef.current;
    if (!wrap || !el) { setPill((p) => ({ ...p, show: false })); return; }
    const w = wrap.getBoundingClientRect(), r = el.getBoundingClientRect();
    setPill({ left: r.left - w.left, width: r.width, show: true });
  }, []);

  // Pill follows the section currently in view.
  useEffect(() => {
    if (!isLanding) return;
    const spy = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (!e.isIntersecting) continue;
          activeRef.current = `#${e.target.id}`;
          const el = navRef.current?.querySelector<HTMLElement>(`[data-href="#${e.target.id}"]`);
          moveTo(el ?? null);
        }
      },
      { rootMargin: "-45% 0px -50% 0px" },
    );
    for (const s of SECTIONS) {
      const el = document.getElementById(s.href.slice(1));
      if (el) spy.observe(el);
    }
    return () => spy.disconnect();
  }, [isLanding, moveTo]);

  return (
    <div className="flex min-h-screen flex-col">
      <header className="fixed inset-x-0 top-0 z-50 px-3 pt-3 sm:px-5 sm:pt-4">
        <nav
          className={`mx-auto flex max-w-6xl items-center gap-3 rounded-2xl border px-3 transition-all duration-300 sm:px-4 ${
            scrolled
              ? "border-line bg-surface/80 py-2 shadow-panel backdrop-blur-xl backdrop-saturate-150"
              : "border-transparent py-3"
          }`}
        >
          <Link href="/" className="btn-spring flex shrink-0 items-center gap-2.5 rounded-lg">
            <span className="grid size-8 place-items-center rounded-lg bg-accent font-display text-[13px] font-extrabold text-accent-ink">TP</span>
            <span className="font-display text-[15px] font-extrabold tracking-tight">TalentPilot</span>
          </Link>

          {isLanding && (
            <div ref={navRef} className="relative mx-auto hidden items-center gap-1 md:flex" onMouseLeave={() => moveTo(navRef.current?.querySelector<HTMLElement>(`[data-href="${activeRef.current}"]`) ?? null)}>
              <span
                aria-hidden
                className="pointer-events-none absolute top-1/2 h-9 rounded-full bg-surface-2"
                style={{
                  transform: `translate(${pill.left}px,-50%)`,
                  width: pill.width,
                  opacity: pill.show ? 1 : 0,
                  transition: "transform .5s var(--spring), width .5s var(--spring), opacity .25s ease",
                }}
              />
              {SECTIONS.map((s) => (
                <a
                  key={s.href}
                  href={s.href}
                  data-href={s.href}
                  onMouseEnter={(e) => moveTo(e.currentTarget)}
                  onFocus={(e) => moveTo(e.currentTarget)}
                  className="relative z-10 rounded-full px-3.5 py-2 text-[13.5px] font-medium text-ink-2 hover:text-ink"
                >
                  {s.label}
                </a>
              ))}
            </div>
          )}

          <div className="ml-auto flex items-center gap-2">
            <ThemeToggle />
            <Link href="/login" className="btn-spring hidden rounded-lg px-3 py-2 text-[13.5px] font-medium text-ink-2 hover:text-ink sm:block">Sign in</Link>
            <Link href="/register" className="btn-spring whitespace-nowrap rounded-lg bg-accent px-3 py-2.5 text-[13.5px] font-semibold text-accent-ink hover:bg-accent-hover sm:px-4">
              <span className="sm:hidden">Sign up</span><span className="hidden sm:inline">Create account</span>
            </Link>
            {isLanding && (
              <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-label={open ? "Close menu" : "Open menu"}
                className="btn-spring grid size-9 place-items-center rounded-lg border border-line bg-surface md:hidden">
                {open ? <X className="size-4" /> : <Menu className="size-4" />}
              </button>
            )}
          </div>
        </nav>

        {isLanding && open && (
          <div className="panel-in mx-auto mt-2 max-w-6xl rounded-2xl border border-line bg-surface p-2 shadow-panel md:hidden">
            {SECTIONS.map((s) => (
              <a key={s.href} href={s.href} onClick={() => setOpen(false)}
                className="block rounded-lg px-3 py-2.5 text-sm font-medium text-ink-2 hover:bg-surface-2 hover:text-ink">{s.label}</a>
            ))}
          </div>
        )}
      </header>

      <main className="flex-1 pt-20">{children}</main>

      <footer className="border-t border-line bg-surface px-5 py-6 text-center text-xs text-ink-3">
        TalentPilot AI · ATS scores are estimates and cannot guarantee any employer&apos;s screening result.
      </footer>
    </div>
  );
}
