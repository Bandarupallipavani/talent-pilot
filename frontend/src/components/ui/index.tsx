"use client";

import clsx from "clsx";
import { AlertTriangle, Inbox, Loader2, X } from "lucide-react";
import { forwardRef, useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from "react";
import { humanize } from "@/lib/format";

/* ------------------------------------------------------------------ buttons */
type Variant = "primary" | "secondary" | "ghost" | "danger" | "warn";
const variants: Record<Variant, string> = {
  primary: "bg-accent text-accent-ink hover:bg-accent-hover border-transparent",
  secondary: "bg-surface text-ink border-line-strong hover:bg-surface-2",
  ghost: "bg-transparent text-ink-2 border-transparent hover:bg-surface-2 hover:text-ink",
  danger: "bg-surface text-bad border-line-strong hover:bg-bad-soft",
  warn: "bg-warn text-white dark:text-[#1d1405] border-transparent hover:opacity-90",
};

export const Button = forwardRef<HTMLButtonElement, ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: "sm" | "md"; loading?: boolean; icon?: ReactNode }>(
  function Button({ variant = "secondary", size = "md", loading, icon, className, children, disabled, ...rest }, ref) {
    return (
      <button
        ref={ref}
        disabled={disabled || loading}
        className={clsx(
          "inline-flex items-center justify-center gap-1.5 rounded-md border font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-50",
          size === "sm" ? "h-7 px-2.5 text-[13px]" : "h-9 px-3.5 text-sm",
          variants[variant],
          className,
        )}
        {...rest}
      >
        {loading ? <Loader2 className="size-4 animate-spin" aria-hidden /> : icon}
        {children}
      </button>
    );
  },
);

/* ------------------------------------------------------------------ form controls */
const control = "rounded-md border border-line-strong bg-surface px-3 text-sm text-ink placeholder:text-ink-3 focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 disabled:opacity-60";

/** Control classes; a caller's own width/height class replaces the default instead of fighting it in the cascade. */
function ctl(extra: string, className?: string) {
  const c = className ?? "";
  return clsx(control, !/(^|\s)w-/.test(c) && "w-full", /(^|\s)h-/.test(c) ? extra.replace(/\bh-9\b/, "") : extra, c);
}

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(function Input({ className, ...p }, ref) {
  return <input ref={ref} className={ctl("h-9", className)} {...p} />;
});

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea({ className, ...p }, ref) {
  return <textarea ref={ref} className={ctl("min-h-24 py-2 leading-relaxed", className)} {...p} />;
});

export function Select({ className, options, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { options: (string | { value: string; label: string })[] }) {
  return (
    <select className={ctl("h-9 pr-8", className)} {...p}>
      {options.map((o) => (typeof o === "string" ? <option key={o} value={o}>{o ? humanize(o) : "Any"}</option> : <option key={o.value} value={o.value}>{o.label}</option>))}
    </select>
  );
}

/** `group` renders a div instead of a label — use it when the control contains buttons (e.g. TagInput). */
export function Field({ label, hint, error, children, className, group }: { label: string; hint?: ReactNode; error?: string; children: ReactNode; className?: string; group?: boolean }) {
  const Tag = group ? "div" : "label";
  return (
    <Tag className={clsx("block space-y-1.5", className)} {...(group ? { role: "group", "aria-label": label } : {})}>
      <span className="block text-[13px] font-medium text-ink-2">{label}</span>
      {children}
      {error ? <span className="block text-xs text-bad">{error}</span> : hint ? <span className="block text-xs text-ink-3">{hint}</span> : null}
    </Tag>
  );
}

export function Checkbox({ label, checked, onChange, disabled }: { label: ReactNode; checked: boolean; onChange: (v: boolean) => void; disabled?: boolean }) {
  return (
    <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-ink-2">
      <input type="checkbox" className="size-4 accent-[var(--accent)]" checked={checked} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
      {label}
    </label>
  );
}

/* ------------------------------------------------------------------ badges */
type Tone = "neutral" | "accent" | "ok" | "warn" | "bad" | "info";
const tones: Record<Tone, string> = {
  neutral: "bg-surface-2 text-ink-2 border-line",
  accent: "bg-accent-soft text-accent border-transparent",
  ok: "bg-ok-soft text-ok border-transparent",
  warn: "bg-warn-soft text-warn border-transparent",
  bad: "bg-bad-soft text-bad border-transparent",
  info: "bg-info-soft text-info border-transparent",
};

export function Badge({ tone = "neutral", children, className }: { tone?: Tone; children: ReactNode; className?: string }) {
  return <span className={clsx("inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-xs font-medium whitespace-nowrap", tones[tone], className)}>{children}</span>;
}

const STATUS_TONE: Record<string, Tone> = {
  strong_match: "ok", good_match: "accent", stretch: "warn", not_suitable: "bad",
  completed: "ok", parsed: "ok", granted: "ok", applied: "accent", selected: "ok", joined: "ok", placed: "ok", offer_received: "ok", sent: "ok", active: "ok", paid: "ok", captured: "ok", healthy: "ok", ok: "ok",
  awaiting_approval: "warn", pending: "warn", pending_approval: "warn", waiting_approval: "warn", consent_requested: "warn", requested: "warn", not_configured: "warn", trialing: "info",
  running: "info", queued: "info", processing: "info", uploaded: "info", interview_scheduled: "info", interview: "info", under_review: "info", shortlisted: "accent", sent_to_employer: "accent", employer_review: "info",
  failed: "bad", rejected: "bad", denied: "bad", revoked: "bad", withdrawn: "neutral", cancelled: "neutral", expired: "neutral", declined: "neutral", error: "bad", disabled: "neutral",
};

export function StatusBadge({ status, label }: { status?: string | null; label?: string }) {
  if (!status) return <Badge>—</Badge>;
  return <Badge tone={STATUS_TONE[status] ?? "neutral"}>{label ?? humanize(status)}</Badge>;
}

/* ------------------------------------------------------------------ layout */
export function PageHeader({ title, description, actions, eyebrow }: { title: ReactNode; description?: ReactNode; actions?: ReactNode; eyebrow?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-4">
      <div className="min-w-0">
        {eyebrow && <div className="mb-1 text-xs font-medium tracking-wide text-ink-3 uppercase">{eyebrow}</div>}
        <h1 className="text-xl font-semibold tracking-tight text-ink">{title}</h1>
        {description && <div className="mt-1 max-w-3xl text-sm text-ink-3">{description}</div>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function Panel({ title, actions, children, className, bodyClass, description, flush }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; bodyClass?: string; description?: ReactNode; flush?: boolean }) {
  return (
    <section className={clsx("rounded-lg border border-line bg-surface shadow-panel", className)}>
      {(title || actions) && (
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 border-b border-line px-4 py-2.5">
          <div className="min-w-0">
            {title && <h2 className="text-sm font-semibold text-ink">{title}</h2>}
            {description && <div className="mt-0.5 text-xs text-ink-3">{description}</div>}
          </div>
          {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
        </div>
      )}
      <div className={clsx(flush ? "" : "p-4", bodyClass)}>{children}</div>
    </section>
  );
}

export function Stat({ label, value, sub, tone }: { label: string; value: ReactNode; sub?: ReactNode; tone?: Tone }) {
  return (
    <div className="min-w-0 bg-surface px-4 py-3">
      <div className="truncate text-xs text-ink-3">{label}</div>
      <div className={clsx("num mt-0.5 text-2xl font-semibold", tone === "warn" ? "text-warn" : tone === "bad" ? "text-bad" : tone === "ok" ? "text-ok" : "text-ink")}>{value}</div>
      {sub && <div className="mt-0.5 truncate text-xs text-ink-3">{sub}</div>}
    </div>
  );
}

/** A ruled strip of stats (ledger style) instead of a grid of floating cards. */
export function StatStrip({ children }: { children: ReactNode }) {
  return <div className="grid grid-cols-2 gap-px overflow-hidden rounded-lg border border-line bg-line shadow-panel sm:grid-cols-3 lg:grid-cols-6">{children}</div>;
}

/* ------------------------------------------------------------------ tables */
export function Table({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx("overflow-x-auto", className)}>
      <table className="w-full border-collapse text-sm">{children}</table>
    </div>
  );
}
export const Th = ({ children, className, ...p }: React.ThHTMLAttributes<HTMLTableCellElement>) => (
  <th className={clsx("border-b border-line bg-surface-2/60 px-3 py-2 text-left text-xs font-medium whitespace-nowrap text-ink-3", className)} {...p}>{children}</th>
);
export const Td = ({ children, className, ...p }: React.TdHTMLAttributes<HTMLTableCellElement>) => (
  <td className={clsx("border-b border-line px-3 py-2.5 align-top text-ink-2", className)} {...p}>{children}</td>
);

/* ------------------------------------------------------------------ states */
export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 px-4 py-10 text-sm text-ink-3" role="status">
      <Loader2 className="size-4 animate-spin" aria-hidden /> {label}
    </div>
  );
}

export function EmptyState({ title, children, action, icon }: { title: string; children?: ReactNode; action?: ReactNode; icon?: ReactNode }) {
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center">
      <div className="mb-3 text-ink-3">{icon ?? <Inbox className="size-6" aria-hidden />}</div>
      <div className="text-sm font-medium text-ink">{title}</div>
      {children && <div className="mt-1 max-w-md text-sm text-ink-3">{children}</div>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const msg = error instanceof Error ? error.message : "Something went wrong";
  return (
    <div className="m-4 flex items-start gap-3 rounded-md border border-bad/30 bg-bad-soft px-4 py-3 text-sm text-bad">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="flex-1">{msg}</div>
      {retry && <Button size="sm" onClick={retry}>Retry</Button>}
    </div>
  );
}

/** Render loading / error / empty states consistently around a query. */
export function Query<T>({ q, empty, children }: { q: { data?: T; isLoading: boolean; error: unknown; refetch: () => void }; empty?: (d: T) => ReactNode | false; children: (d: T) => ReactNode }) {
  if (q.isLoading) return <Spinner />;
  if (q.error) return <ErrorState error={q.error} retry={q.refetch} />;
  if (q.data === undefined) return null;
  const e = empty?.(q.data);
  if (e) return <>{e}</>;
  return <>{children(q.data)}</>;
}

/** A notice that something is waiting on a person — the amber "approval edge". */
export function Notice({ tone = "warn", title, children, actions }: { tone?: "warn" | "info" | "bad" | "ok"; title: ReactNode; children?: ReactNode; actions?: ReactNode }) {
  const c = { warn: "border-l-warn bg-warn-soft", info: "border-l-info bg-info-soft", bad: "border-l-bad bg-bad-soft", ok: "border-l-ok bg-ok-soft" }[tone];
  return (
    <div className={clsx("flex flex-wrap items-start justify-between gap-3 rounded-md border border-line border-l-4 px-4 py-3", c)}>
      <div className="min-w-0">
        <div className="text-sm font-medium text-ink">{title}</div>
        {children && <div className="mt-0.5 text-sm text-ink-2">{children}</div>}
      </div>
      {actions && <div className="flex shrink-0 gap-2">{actions}</div>}
    </div>
  );
}

/* ------------------------------------------------------------------ modal */
export function Modal({ open, onClose, title, children, footer, wide }: { open: boolean; onClose: () => void; title: string; children: ReactNode; footer?: ReactNode; wide?: boolean }) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onClose={onClose}
      onClick={(e) => e.target === ref.current && onClose()}
      className={clsx("m-auto w-[calc(100%-2rem)] rounded-lg border border-line bg-surface p-0 text-ink shadow-xl backdrop:bg-[var(--overlay)]", wide ? "max-w-3xl" : "max-w-lg")}
    >
      {open && (
        <div className="flex max-h-[85vh] flex-col">
          <div className="flex items-center justify-between border-b border-line px-5 py-3">
            <h2 id={id} className="text-base font-semibold">{title}</h2>
            <button className="rounded p-1 text-ink-3 hover:bg-surface-2 hover:text-ink" onClick={onClose} aria-label="Close"><X className="size-4" /></button>
          </div>
          <div className="overflow-y-auto px-5 py-4">{children}</div>
          {footer && <div className="flex justify-end gap-2 border-t border-line px-5 py-3">{footer}</div>}
        </div>
      )}
    </dialog>
  );
}

/* ------------------------------------------------------------------ tabs & pagination */
export function Tabs<T extends string>({ tabs, value, onChange }: { tabs: { id: T; label: ReactNode }[]; value: T; onChange: (v: T) => void }) {
  return (
    <div className="mb-4 flex gap-1 overflow-x-auto overflow-y-hidden border-b border-line" role="tablist">
      {tabs.map((t) => (
        <button
          key={t.id}
          role="tab"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={clsx("-mb-px border-b-2 px-3 py-2 text-sm whitespace-nowrap", value === t.id ? "border-accent font-medium text-ink" : "border-transparent text-ink-3 hover:text-ink")}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function Pagination({ page, pages, total, onPage }: { page: number; pages: number; total: number; onPage: (p: number) => void }) {
  if (pages <= 1) return <div className="px-3 py-2 text-xs text-ink-3">{total} total</div>;
  return (
    <div className="flex items-center justify-between px-3 py-2 text-xs text-ink-3">
      <span className="num">{total} total · page {page} of {pages}</span>
      <div className="flex gap-1">
        <Button size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</Button>
        <Button size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</Button>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ evidence: score meter */
const PARTS: { key: string; label: string; color: string }[] = [
  { key: "skills_score", label: "Skills", color: "var(--accent)" },
  { key: "experience_score", label: "Experience", color: "var(--info)" },
  { key: "education_score", label: "Education", color: "var(--ok)" },
  { key: "semantic_score", label: "Similarity", color: "var(--warn)" },
  { key: "preference_score", label: "Preferences", color: "var(--ink-3)" },
];

/**
 * The score never appears alone: the number sits next to its component scores so the reason is always visible.
 */
export function ScoreMeter({ m, compact }: { m: Record<string, any>; compact?: boolean }) {
  const overall = Math.round(m.overall ?? m.score ?? 0);
  return (
    <div className={clsx("flex items-center gap-3", compact ? "min-w-40" : "")}>
      <div className={clsx("num font-semibold", compact ? "w-8 text-base" : "w-12 text-2xl", overall >= 80 ? "text-ok" : overall >= 60 ? "text-accent" : overall >= 45 ? "text-warn" : "text-bad")}>{overall}</div>
      <div className="flex-1 space-y-0.5" aria-label={`Match ${overall} of 100`}>
        {PARTS.filter((p) => m[p.key] != null).map((p) => (
          <div key={p.key} className="flex items-center gap-2" title={`${p.label}: ${Math.round(m[p.key])}`}>
            {!compact && <span className="w-20 shrink-0 text-[11px] text-ink-3">{p.label}</span>}
            <div className="h-1 flex-1 overflow-hidden rounded-full bg-surface-2">
              <div className="h-full rounded-full" style={{ width: `${Math.max(2, m[p.key])}%`, background: p.color }} />
            </div>
            {!compact && <span className="num w-7 text-right text-[11px] text-ink-3">{Math.round(m[p.key])}</span>}
          </div>
        ))}
      </div>
    </div>
  );
}

export function ScoreLegend() {
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-ink-3" aria-hidden>
      {PARTS.map((p) => (
        <span key={p.key} className="flex items-center gap-1"><span className="h-1 w-3 rounded-full" style={{ background: p.color }} />{p.label}</span>
      ))}
    </div>
  );
}

export function SkillList({ skills, tone = "neutral", max = 12 }: { skills?: string[]; tone?: Tone; max?: number }) {
  if (!skills?.length) return <span className="text-ink-3">—</span>;
  return (
    <div className="flex flex-wrap gap-1">
      {skills.slice(0, max).map((s) => <Badge key={s} tone={tone}>{s}</Badge>)}
      {skills.length > max && <Badge>+{skills.length - max}</Badge>}
    </div>
  );
}

export function KV({ rows }: { rows: [ReactNode, ReactNode][] }) {
  return (
    <dl className="grid grid-cols-[minmax(7rem,auto)_1fr] gap-x-4 gap-y-2 text-sm">
      {rows.map(([k, v], i) => (
        <div key={i} className="contents">
          <dt className="text-ink-3">{k}</dt>
          <dd className="min-w-0 text-ink">{v ?? "—"}</dd>
        </div>
      ))}
    </dl>
  );
}

export function FileButton({ accept, onFile, children, loading, variant = "primary" }: { accept: string; onFile: (f: File) => void; children: ReactNode; loading?: boolean; variant?: Variant }) {
  const ref = useRef<HTMLInputElement>(null);
  return (
    <>
      <input ref={ref} type="file" accept={accept} className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
      <Button variant={variant} loading={loading} onClick={() => ref.current?.click()}>{children}</Button>
    </>
  );
}

/** Free-text list editor: Enter or comma adds, × removes. */
export function TagInput({ value, onChange, placeholder, max = 20, "aria-label": label }: { value: string[]; onChange: (v: string[]) => void; placeholder?: string; max?: number; "aria-label"?: string }) {
  const [draft, setDraft] = useState("");
  const add = (raw: string) => {
    const parts = raw.split(",").map((s) => s.trim()).filter(Boolean);
    const next = [...value];
    for (const p of parts) if (!next.some((x) => x.toLowerCase() === p.toLowerCase()) && next.length < max) next.push(p.slice(0, 80));
    onChange(next);
    setDraft("");
  };
  return (
    <div className={clsx(control, "flex min-h-9 w-full flex-wrap items-center gap-1 py-1")}>
      {value.map((t) => (
        <span key={t} className="inline-flex items-center gap-1 rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink">
          {t}
          <button type="button" className="text-ink-3 hover:text-bad" onClick={() => onChange(value.filter((x) => x !== t))} aria-label={`Remove ${t}`}>×</button>
        </span>
      ))}
      <input
        className="min-w-24 flex-1 bg-transparent text-sm outline-none placeholder:text-ink-3"
        value={draft}
        placeholder={value.length ? "" : placeholder}
        aria-label={label}
        onChange={(e) => (e.target.value.endsWith(",") ? add(e.target.value) : setDraft(e.target.value))}
        onKeyDown={(e) => {
          if (e.key === "Enter") { e.preventDefault(); if (draft.trim()) add(draft); }
          else if (e.key === "Backspace" && !draft && value.length) onChange(value.slice(0, -1));
        }}
        onBlur={() => draft.trim() && add(draft)}
      />
    </div>
  );
}

export function Toggle({ checked, onChange, label, hint, disabled }: { checked: boolean; onChange: (v: boolean) => void; label: ReactNode; hint?: ReactNode; disabled?: boolean }) {
  return (
    <label className={clsx("flex items-start justify-between gap-4 py-2", disabled && "opacity-60")}>
      <span><span className="block text-sm text-ink">{label}</span>{hint && <span className="block text-xs text-ink-3">{hint}</span>}</span>
      <button
        type="button" role="switch" aria-checked={checked} disabled={disabled} onClick={() => onChange(!checked)}
        className={clsx("relative mt-0.5 h-5 w-9 shrink-0 rounded-full border transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent", checked ? "border-accent bg-accent" : "border-line-strong bg-surface-2")}
      >
        <span className={clsx("absolute top-0.5 left-0 size-3.5 rounded-full bg-white shadow transition-transform", checked ? "translate-x-4" : "translate-x-0.5")} />
      </button>
    </label>
  );
}
