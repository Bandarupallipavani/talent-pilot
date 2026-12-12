"use client";

import { ArrowRight, Lightbulb, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, Field, Input, Panel, Query, Select, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

export const CONF = { high: { tone: "bad", label: "Likely" }, medium: { tone: "warn", label: "Possible" }, low: { tone: "neutral", label: "Worth checking" } } as const;

export function DebriefBody({ d }: { d: any }) {
  return (
    <div className="space-y-5">
      <div>
        <div className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-3">Most likely reasons</div>
        <ul className="space-y-3">
          {d.reasons.map((r: any) => {
            const c = CONF[r.confidence as keyof typeof CONF] ?? CONF.low;
            return (
              <li key={r.code} className="text-sm">
                <div className="flex flex-wrap items-center gap-2"><Badge tone={c.tone}>{c.label}</Badge><span className="font-medium text-ink">{r.title}</span></div>
                <p className="mt-1 text-ink-2">{r.detail}</p>
                {r.evidence?.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">{r.evidence.map((e: string, i: number) => <span key={i} className="rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink-2">{e}</span>)}</div>
                )}
              </li>
            );
          })}
        </ul>
      </div>
      <div>
        <div className="mb-2 text-xs font-medium uppercase tracking-wide text-ink-3">What to do next</div>
        <ol className="space-y-2">
          {d.plan.map((p: any, i: number) => (
            <li key={p.code} className="flex items-start gap-3 rounded-md border border-line p-3 text-sm">
              <span className="num flex size-6 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-semibold text-accent-ink">{i + 1}</span>
              <div className="min-w-0 flex-1"><div className="font-medium text-ink">{p.title}</div><p className="text-ink-2">{p.detail}</p></div>
              {p.link && <Link href={p.link}><Button size="sm" icon={<ArrowRight className="size-3.5" />}>{p.action}</Button></Link>}
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}

/** Shown on a rejected application: likely reasons, a plan, and a box for what the employer said. */
export function DebriefPanel({ applicationId }: { applicationId: string }) {
  const path = `/student/applications/${applicationId}/debrief`;
  const q = useApi<any>(path);
  const [reason, setReason] = useState<string | null>(null);
  const save = useAction(() => api.put(path, { employer_reason: reason ?? "" }), { invalidate: [path, "/student/debriefs"], success: "Debrief updated.", onSuccess: () => setReason(null) });
  return (
    <div id="debrief" className="scroll-mt-20">
      <Panel title="What probably happened" description={q.data?.stage_label}>
        <Query q={q}>
          {(d) => (
            <div className="space-y-5">
              <DebriefBody d={d} />
              <div className="border-t border-line pt-4">
                <Field label="Did the employer say why?" hint="Paste or summarise their reply. It changes the debrief and stays private to you.">
                  <Textarea rows={3} maxLength={3000} value={reason ?? d.employer_reason ?? ""} onChange={(e) => setReason(e.target.value)} placeholder="e.g. “We went ahead with candidates who have more backend experience.”" />
                </Field>
                <div className="mt-2 flex justify-end"><Button size="sm" disabled={reason === null} loading={save.isPending} onClick={() => save.mutate()}>Update debrief</Button></div>
              </div>
              <p className="text-xs text-ink-3">{d.disclaimer}</p>
            </div>
          )}
        </Query>
      </Panel>
    </div>
  );
}

// ------------------------------------------------------------------ share form
type Round = { kind: string; name: string; duration_minutes: string; topics: string; questions: string; notes: string };
export type ReportForm = {
  company_name: string; role_title: string; level: string; interviewed_on: string; mode: string; outcome: string; difficulty: string;
  tips: string; rounds: Round[]; interview_id?: string | null; application_id?: string | null;
};
const blankRound = (kind = "technical"): Round => ({ kind, name: "", duration_minutes: "", topics: "", questions: "", notes: "" });
export const blankReport = (): ReportForm => ({ company_name: "", role_title: "", level: "fresher", interviewed_on: "", mode: "online", outcome: "waiting", difficulty: "3", tips: "", rounds: [blankRound("online_test")] });

export function fromPrefill(p: any): ReportForm {
  const base = blankReport();
  if (!p?.company_name) return base;
  return {
    ...base, company_name: p.company_name, role_title: p.role_title ?? "", interviewed_on: p.interviewed_on ?? "", mode: p.mode ?? "online",
    outcome: p.outcome ?? "waiting", interview_id: p.interview_id, application_id: p.application_id,
    rounds: p.rounds?.length ? p.rounds.map((r: any) => ({ ...blankRound(r.kind), name: r.name ?? "", duration_minutes: r.duration_minutes ? String(r.duration_minutes) : "" })) : base.rounds,
  };
}

export function toBody(f: ReportForm) {
  const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);
  return {
    ...f, difficulty: Number(f.difficulty), tips: f.tips || null, interview_id: f.interview_id || null, application_id: f.application_id || null,
    rounds: f.rounds.map((r) => ({ kind: r.kind, name: r.name || null, duration_minutes: r.duration_minutes ? Number(r.duration_minutes) : null,
      topics: r.topics.split(",").map((x) => x.trim()).filter(Boolean), questions: lines(r.questions), notes: r.notes || null })),
  };
}

export function ReportFields({ f, setF, kinds, locked = false }: { f: ReportForm; setF: (f: ReportForm) => void; kinds: Record<string, string>; locked?: boolean }) {
  const kindOpts = Object.entries(kinds).map(([value, label]) => ({ value, label }));
  const setRound = (i: number, patch: Partial<Round>) => setF({ ...f, rounds: f.rounds.map((r, j) => (j === i ? { ...r, ...patch } : r)) });
  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Company"><Input disabled={locked} value={f.company_name} maxLength={200} onChange={(e) => setF({ ...f, company_name: e.target.value })} /></Field>
        <Field label="Role"><Input disabled={locked} value={f.role_title} maxLength={200} onChange={(e) => setF({ ...f, role_title: e.target.value })} /></Field>
        <Field label="When" hint="Only the month is kept"><Input type="date" disabled={locked} value={f.interviewed_on} onChange={(e) => setF({ ...f, interviewed_on: e.target.value })} /></Field>
        <Field label="Level"><Select disabled={locked} value={f.level} onChange={(e) => setF({ ...f, level: e.target.value })} options={[{ value: "internship", label: "Internship" }, { value: "fresher", label: "Fresher" }, { value: "experienced", label: "Experienced" }]} /></Field>
        <Field label="Mode"><Select disabled={locked} value={f.mode} onChange={(e) => setF({ ...f, mode: e.target.value })} options={[{ value: "online", label: "Online" }, { value: "onsite", label: "At the office" }, { value: "campus", label: "Campus drive" }, { value: "mixed", label: "Mixed" }]} /></Field>
        <Field label="Outcome"><Select value={f.outcome} onChange={(e) => setF({ ...f, outcome: e.target.value })} options={[{ value: "waiting", label: "Still waiting" }, { value: "selected", label: "Selected" }, { value: "rejected", label: "Not selected" }, { value: "withdrew", label: "I withdrew" }]} /></Field>
        <Field label="Overall difficulty"><Select value={f.difficulty} onChange={(e) => setF({ ...f, difficulty: e.target.value })} options={[{ value: "1", label: "1 · Easy" }, { value: "2", label: "2" }, { value: "3", label: "3 · Moderate" }, { value: "4", label: "4" }, { value: "5", label: "5 · Very hard" }]} /></Field>
      </div>
      <div className="space-y-3">
        <div className="text-sm font-medium text-ink">Rounds, in order</div>
        {f.rounds.map((r, i) => (
          <div key={i} className="space-y-3 rounded-md border border-line p-3">
            <div className="flex flex-wrap items-end gap-3">
              <span className="num pb-2 text-sm text-ink-3">{i + 1}.</span>
              <Field label="Type" className="min-w-44 flex-1"><Select value={r.kind} onChange={(e) => setRound(i, { kind: e.target.value })} options={kindOpts} /></Field>
              <Field label="Name (optional)" className="min-w-44 flex-1"><Input value={r.name} maxLength={80} placeholder="e.g. Technical round 1" onChange={(e) => setRound(i, { name: e.target.value })} /></Field>
              <Field label="Minutes" className="w-24"><Input type="number" min={1} max={600} value={r.duration_minutes} onChange={(e) => setRound(i, { duration_minutes: e.target.value })} /></Field>
              {f.rounds.length > 1 && <Button size="sm" variant="ghost" aria-label="Remove round" icon={<Trash2 className="size-4" />} onClick={() => setF({ ...f, rounds: f.rounds.filter((_, j) => j !== i) })} />}
            </div>
            <Field label="Topics" hint="Comma separated, e.g. arrays, SQL joins, OOP"><Input value={r.topics} onChange={(e) => setRound(i, { topics: e.target.value })} /></Field>
            <Field label="Questions you remember" hint="One per line. Leave out anything you agreed to keep confidential."><Textarea rows={3} value={r.questions} onChange={(e) => setRound(i, { questions: e.target.value })} /></Field>
            <Field label="Notes (optional)"><Input value={r.notes} maxLength={1000} placeholder="Format, platform, what the interviewer focused on…" onChange={(e) => setRound(i, { notes: e.target.value })} /></Field>
          </div>
        ))}
        {f.rounds.length < 10 && <Button size="sm" icon={<Plus className="size-4" />} onClick={() => setF({ ...f, rounds: [...f.rounds, blankRound()] })}>Add a round</Button>}
      </div>
      <Field label="Tips for the next student (optional)"><Textarea rows={3} maxLength={3000} value={f.tips} onChange={(e) => setF({ ...f, tips: e.target.value })} /></Field>
      <p className="flex items-start gap-2 text-xs text-ink-3"><Lightbulb className="mt-0.5 size-3.5 shrink-0" />Your name is never shown. Emails, phone numbers and links are removed, and only the month is kept. You can hide or delete your report at any time.</p>
    </div>
  );
}
