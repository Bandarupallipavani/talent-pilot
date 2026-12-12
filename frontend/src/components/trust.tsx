"use client";

import { BadgeCheck, Clock, Eye, ShieldAlert, ShieldCheck, ShieldX } from "lucide-react";
import { Badge, Notice } from "@/components/ui";
import { fmtDate } from "@/lib/format";

export interface ScamSignal { code: string; label: string; weight: number; evidence: string }
export interface ScamCheck { level: "low" | "medium" | "high"; score: number; signals: ScamSignal[]; notes: string[]; disclaimer?: string }

export const inr = (v?: number | null) => (v == null ? "—" : `₹${Math.round(v).toLocaleString("en-IN")}`);
export const lakh = (v?: number | null) => (v == null ? "—" : `₹${(v / 100_000).toLocaleString("en-IN", { maximumFractionDigits: 2 })} L`);

const LEVEL = {
  high: { tone: "bad" as const, label: "Likely scam", icon: ShieldX },
  medium: { tone: "warn" as const, label: "Check carefully", icon: ShieldAlert },
  low: { tone: "ok" as const, label: "No scam signs found", icon: ShieldCheck },
};

/** Compact risk pill for lists. Renders nothing for low risk unless `always`. */
export function ScamBadge({ check, always }: { check?: ScamCheck | null; always?: boolean }) {
  if (!check || (check.level === "low" && !always)) return null;
  const l = LEVEL[check.level];
  const Icon = l.icon;
  return <Badge tone={l.tone}><Icon className="size-3" aria-hidden />{l.label}</Badge>;
}

export function ScamSignals({ check }: { check: ScamCheck }) {
  return (
    <ul className="space-y-2">
      {check.signals.map((s) => (
        <li key={s.code} className="text-sm">
          <div className="font-medium text-ink">{s.label}</div>
          {s.evidence && <div className="mt-0.5 rounded bg-surface-2 px-2 py-1 font-mono text-xs text-ink-2 break-words">{s.evidence}</div>}
        </li>
      ))}
    </ul>
  );
}

/** Warning block for a job or email. Nothing for low risk. */
export function ScamNotice({ check, what = "posting" }: { check?: ScamCheck | null; what?: string }) {
  if (!check || check.level === "low") return null;
  const high = check.level === "high";
  return (
    <Notice tone={high ? "bad" : "warn"} title={high ? `This ${what} shows strong signs of a job scam` : `Check this ${what} carefully before you respond`}>
      <div className="mt-2"><ScamSignals check={check} /></div>
      <p className="mt-2 text-xs text-ink-3">Genuine employers never ask you to pay to get a job. Verify the recruiter on the company&apos;s official website before sharing documents.</p>
    </Notice>
  );
}

export interface Evidence {
  id: string;
  status: "verified" | "invalid" | "revoked";
  payload?: any;
  signature?: string;
  key_id?: string;
  revoked_at?: string | null;
  shared_with_employers?: boolean;
}

/** A signed InterviewForge result, as an employer or verifier sees it. */
export function EvidenceCard({ e, actions }: { e: Evidence; actions?: React.ReactNode }) {
  const p = e.payload;
  if (e.status === "revoked" || !p) {
    return (
      <div className="rounded-md border border-line p-4 text-sm">
        <div className="flex items-center gap-2 font-medium text-ink"><ShieldX className="size-4 text-bad" />Badge revoked</div>
        <p className="mt-1 text-ink-3">The holder withdrew this badge{e.revoked_at ? ` on ${fmtDate(e.revoked_at)}` : ""}. Its result is no longer shown.</p>
        {actions && <div className="mt-3 flex gap-2">{actions}</div>}
      </div>
    );
  }
  const c = p.conditions ?? {};
  const r = p.result ?? {};
  return (
    <div className="rounded-md border border-line p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="font-medium text-ink">{p.assessment?.title}</div>
          <div className="text-xs text-ink-3">{p.holder} · completed {fmtDate(p.completed_at)}{p.assessment?.level ? ` · level ${p.assessment.level}` : ""}</div>
        </div>
        {e.status === "verified"
          ? <Badge tone="ok"><BadgeCheck className="size-3" aria-hidden />Signature verified</Badge>
          : <Badge tone="bad"><ShieldX className="size-3" aria-hidden />Signature invalid</Badge>}
      </div>
      <div className="mt-3 flex flex-wrap items-baseline gap-x-6 gap-y-1">
        <div><span className="num font-display text-2xl font-bold text-ink">{r.score != null ? Math.round(r.score) : "—"}</span><span className="text-sm text-ink-3">/100</span></div>
        {r.pass_mark != null && <span className="text-sm text-ink-2">pass mark {r.pass_mark} · {r.passed ? <span className="text-ok">passed</span> : <span className="text-ink-3">not passed</span>}</span>}
        {r.verdict && <span className="text-sm text-ink-2">{r.verdict}</span>}
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5 text-xs">
        <Badge><Clock className="size-3" aria-hidden />{c.timed ? `Timed, ${c.time_limit_minutes} min` : "Untimed"}</Badge>
        {c.questions != null && <Badge>{c.questions} questions</Badge>}
        <Badge tone={c.tab_switches ? "warn" : "neutral"}><Eye className="size-3" aria-hidden />{c.tab_switches} tab switch{c.tab_switches === 1 ? "" : "es"}</Badge>
        {c.paste_blocked > 0 && <Badge tone="warn">{c.paste_blocked} paste attempt{c.paste_blocked === 1 ? "" : "s"} blocked</Badge>}
        <Badge>{c.ai_graded ? "AI-graded" : "Auto-graded"}</Badge>
      </div>
      {p.topics?.length > 1 && (
        <ul className="mt-3 grid gap-1 text-xs text-ink-2 sm:grid-cols-2">
          {p.topics.map((t: any) => <li key={t.topic} className="flex justify-between gap-2"><span className="truncate">{t.topic}</span><span className="num">{t.score}</span></li>)}
        </ul>
      )}
      <p className="mt-3 text-xs text-ink-3">Issued by TalentPilot from an InterviewForge assessment on {fmtDate(p.issued_at)}. Evidence of one result, not a certification.</p>
      {actions && <div className="mt-3 flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}
