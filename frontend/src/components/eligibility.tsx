"use client";

import { CheckCircle2, CircleHelp, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Badge, Button, Field, Input, KV, Modal, Panel, Select } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

export type Check = { key: string; label: string; required: string; yours: string | null; met: boolean | null; note: string; evidence: string };
export type AcademicResult = { status: "no_criteria" | "eligible" | "not_eligible" | "needs_info"; failed: string[]; unknown: string[]; checks?: Check[] };

export const STATUS = {
  eligible: { tone: "ok", label: "You meet the academic criteria" },
  not_eligible: { tone: "bad", label: "Academic criteria not met" },
  needs_info: { tone: "warn", label: "Add details to check eligibility" },
} as const;

export function AcademicBadge({ a }: { a?: AcademicResult | null }) {
  if (!a || a.status === "no_criteria") return null;
  const s = STATUS[a.status];
  const short = a.status === "eligible" ? "Meets cut-offs" : a.status === "not_eligible" ? "Below cut-off" : "Check eligibility";
  return <Badge tone={s.tone}>{short}</Badge>;
}

export function EligibilityChecks({ checks }: { checks: Check[] }) {
  return (
    <ul className="divide-y divide-line">
      {checks.map((c) => (
        <li key={c.key} className="flex gap-3 py-2.5 text-sm">
          {c.met === true ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok" aria-label="Met" /> : c.met === false ? <XCircle className="mt-0.5 size-4 shrink-0 text-bad" aria-label="Not met" /> : <CircleHelp className="mt-0.5 size-4 shrink-0 text-warn" aria-label="Unknown" />}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4">
              <span className="font-medium text-ink">{c.label}</span>
              <span className="num text-ink-2">needs <span className="text-ink">{c.required}</span> · you <span className={c.met === false ? "font-semibold text-bad" : "text-ink"}>{c.yours ?? "not added"}</span></span>
            </div>
            {c.note && <p className="mt-0.5 text-xs text-ink-3">{c.note}</p>}
            {c.evidence && <p className="mt-0.5 truncate text-xs italic text-ink-3" title={c.evidence}>“{c.evidence}”</p>}
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Profile-page summary of the academic details used for cut-off checks. */
export function AcademicsPanel() {
  const q = useApi<any>("/student/academics");
  const [open, setOpen] = useState(false);
  const e = q.data?.effective ?? {};
  const fr: string[] = q.data?.from_resume ?? [];
  const v = (k: string, fmt: (x: any) => string = String) => (e[k] == null ? "—" : fmt(e[k]) + (fr.includes(k) ? " (resume)" : ""));
  const rows: [string, string][] = [
    ["CGPA", v("cgpa")], ["Graduation %", v("ug_percentage", (x) => `${x}%`)], ["10th / 12th", `${v("percentage_10", (x) => `${x}%`)} / ${v("percentage_12", (x) => `${x}%`)}`],
    ["Active backlogs", v("active_backlogs")], ["Batch", v("graduation_year")], ["Branch", v("branch", (x) => q.data?.branches?.[x] ?? x)],
  ];
  return (
    <Panel title="Academic details" description="Checked against cut-offs like “7 CGPA, no backlogs, 2026 batch”" actions={<Button size="sm" onClick={() => setOpen(true)}>Edit</Button>}>
      <KV rows={rows} />
      <AcademicsModal open={open} onClose={() => setOpen(false)} />
    </Panel>
  );
}

const NUM_FIELDS: { key: string; label: string; hint?: string; step: string; max: number }[] = [
  { key: "cgpa", label: "CGPA (out of 10)", step: "0.01", max: 10 },
  { key: "ug_percentage", label: "Graduation %", hint: "If your university gives percentages", step: "0.01", max: 100 },
  { key: "percentage_10", label: "10th %", step: "0.01", max: 100 },
  { key: "percentage_12", label: "12th / diploma %", step: "0.01", max: 100 },
  { key: "active_backlogs", label: "Active backlogs", step: "1", max: 60 },
  { key: "backlog_history", label: "Backlogs ever (incl. cleared)", step: "1", max: 100 },
  { key: "graduation_year", label: "Graduation year", step: "1", max: 2040 },
  { key: "gap_years", label: "Gap in education (years)", step: "0.5", max: 20 },
];

/** Edit CGPA, percentages, backlogs, batch, branch and gap. Saving re-checks every match. */
export function AcademicsModal({ open, onClose, invalidate = [] }: { open: boolean; onClose: () => void; invalidate?: string[] }) {
  const q = useApi<any>(open ? "/student/academics" : null);
  const [form, setForm] = useState<Record<string, string>>({});
  useEffect(() => {
    if (q.data) setForm(Object.fromEntries(Object.entries({ ...q.data.effective, ...q.data.saved }).map(([k, v]) => [k, v == null ? "" : String(v)])));
  }, [q.data]);
  const save = useAction(() => {
    const body: Record<string, number | string> = {};
    for (const f of NUM_FIELDS) if (form[f.key]?.trim()) body[f.key] = Number(form[f.key]);
    if (form.branch) body.branch = form.branch;
    return api.put("/student/academics", body);
  }, { invalidate: ["/student/academics", "/student/matches", "/student/radar", ...invalidate], success: "Saved. Your matches are being re-checked.", onSuccess: onClose });
  const fromResume: string[] = q.data?.from_resume ?? [];
  const branches = Object.entries(q.data?.branches ?? {}).map(([value, label]) => ({ value, label: label as string }));
  return (
    <Modal open={open} onClose={onClose} wide title="Academic details"
      footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
      <p className="mb-4 text-sm text-ink-2">Used only to check job cut-offs such as “7 CGPA, no active backlogs, 2026 batch”. Leave anything you don&apos;t want to use blank.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        {NUM_FIELDS.map((f) => (
          <Field key={f.key} label={f.label} hint={fromResume.includes(f.key) && !q.data?.saved?.[f.key] ? "From your resume. Save to confirm." : f.hint}>
            <Input type="number" inputMode="decimal" min={0} max={f.max} step={f.step} value={form[f.key] ?? ""} onChange={(e) => setForm({ ...form, [f.key]: e.target.value })} />
          </Field>
        ))}
        <Field label="Branch" hint={fromResume.includes("branch") && !q.data?.saved?.branch ? "From your resume. Save to confirm." : undefined}>
          <Select value={form.branch ?? ""} onChange={(e) => setForm({ ...form, branch: e.target.value })} options={[{ value: "", label: "Not set" }, ...branches]} />
        </Field>
      </div>
    </Modal>
  );
}
