"use client";

import { FileUp, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { inr, lakh, ScamNotice } from "@/components/trust";
import { Badge, Button, Checkbox, EmptyState, Field, FileButton, Input, KV, Modal, Notice, PageHeader, Panel, Query, Select, Tabs, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const KINDS: { key: string; label: string; color: string }[] = [
  { key: "fixed", label: "Fixed pay", color: "bg-accent" },
  { key: "variable", label: "Variable pay", color: "bg-warn" },
  { key: "employer_pf", label: "Employer PF", color: "bg-info" },
  { key: "gratuity", label: "Gratuity", color: "bg-info/60" },
  { key: "insurance", label: "Insurance", color: "bg-ink-3" },
  { key: "one_time", label: "One-time bonuses", color: "bg-ok" },
  { key: "esop", label: "Stock / ESOP", color: "bg-ok/60" },
];
const SEV = { high: "bad", medium: "warn", info: "info" } as const;

function Breakdown({ a }: { a: any }) {
  const total = a.ctc?.annual || Object.values(a.breakdown ?? {}).reduce((s: number, v: any) => s + (v || 0), 0);
  const parts = KINDS.map((k) => ({ ...k, v: a.breakdown?.[k.key] || 0 })).filter((p) => p.v > 0);
  if (!total || !parts.length) return null;
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-surface-2" role="img" aria-label="CTC breakdown">
        {parts.map((p) => <div key={p.key} className={p.color} style={{ width: `${(100 * p.v) / total}%` }} title={`${p.label}: ${inr(p.v)}`} />)}
      </div>
      <ul className="mt-3 grid gap-1 text-sm sm:grid-cols-2">
        {parts.map((p) => (
          <li key={p.key} className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 text-ink-2"><span className={`size-2.5 rounded-sm ${p.color}`} />{p.label}</span>
            <span className="num text-ink">{inr(p.v)} <span className="text-xs text-ink-3">({Math.round((100 * p.v) / total)}%)</span></span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function OfferDetail({ o }: { o: any }) {
  const a = o.analysis ?? {};
  const ih = a.in_hand ?? {};
  return (
    <div className="space-y-6">
      <ScamNotice check={a.scam} what="offer" />
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-md border border-line p-4"><div className="text-xs text-ink-3">Annual CTC</div><div className="num font-display text-2xl font-bold text-ink">{lakh(a.ctc?.annual)}</div><div className="text-xs text-ink-3">{a.ctc?.source === "sum_of_components" ? "Sum of the listed components" : a.ctc?.source === "missing" ? "Not stated in the letter" : "As stated in the letter"}</div></div>
        <div className="rounded-md border border-line p-4"><div className="text-xs text-ink-3">Estimated in-hand / month</div><div className="num font-display text-2xl font-bold text-accent">{inr(ih.monthly)}</div><div className="text-xs text-ink-3">From fixed pay, after PF, tax and professional tax</div></div>
        <div className="rounded-md border border-line p-4"><div className="text-xs text-ink-3">Things to check</div><div className="num font-display text-2xl font-bold text-ink">{(a.flags ?? []).filter((f: any) => f.severity !== "info").length}</div><div className="text-xs text-ink-3">{(a.flags ?? []).filter((f: any) => f.severity === "high").length} high priority</div></div>
      </div>

      <Panel title="Where the CTC goes" description="Only fixed pay reaches your bank account every month">
        <Breakdown a={a} />
        {a.components?.length > 0 && (
          <details className="mt-4 text-sm">
            <summary className="cursor-pointer text-ink-3 hover:text-ink">Components found in the letter ({a.components.length})</summary>
            <table className="mt-2 w-full">
              <thead><tr className="text-xs text-ink-3"><th className="py-1 text-left font-normal">Component</th><th className="py-1 text-right font-normal">Monthly</th><th className="py-1 text-right font-normal">Annual</th></tr></thead>
              <tbody>{a.components.map((c: any) => <tr key={c.label} className="border-t border-line"><td className="py-1.5 text-ink-2">{c.label}</td><td className="num py-1.5 text-right">{inr(c.monthly)}</td><td className="num py-1.5 text-right">{inr(c.annual)}</td></tr>)}</tbody>
            </table>
          </details>
        )}
      </Panel>

      <Panel title="Clauses worth a second look">
        {a.flags?.length ? (
          <ul className="space-y-3">
            {a.flags.map((f: any) => (
              <li key={f.code} className="text-sm">
                <div className="flex items-center gap-2"><Badge tone={SEV[f.severity as keyof typeof SEV]}>{f.severity === "info" ? "Note" : f.severity === "high" ? "High" : "Medium"}</Badge><span className="font-medium text-ink">{f.title}</span></div>
                <p className="mt-1 text-ink-2">{f.detail}</p>
                {f.evidence && <blockquote className="mt-1 border-l-2 border-line pl-3 text-xs text-ink-3">{f.evidence}</blockquote>}
              </li>
            ))}
          </ul>
        ) : <p className="text-sm text-ink-3">No risky clauses found. Still read the whole letter before signing.</p>}
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="In-hand estimate">
          <KV rows={[
            ["Fixed pay (annual)", inr(ih.fixed_annual)],
            ["Your PF contribution", `− ${inr(ih.employee_pf_annual)}`],
            ["Professional tax", `− ${inr(ih.professional_tax_annual)}`],
            ["Income tax", `− ${inr(ih.income_tax_annual)}`],
            ["In-hand (annual)", inr(ih.annual)],
          ]} />
          <ul className="mt-3 list-disc space-y-1 pl-4 text-xs text-ink-3">{(ih.assumptions ?? []).map((x: string) => <li key={x}>{x}</li>)}</ul>
        </Panel>
        <Panel title="Key details">
          <KV rows={[["Company", a.company || "—"], ["Role", a.role || "—"], ["Joining date", a.joining_date ? fmtDate(a.joining_date) : "—"], ["Accept by", a.valid_until ? fmtDate(a.valid_until) : "—"], ["Added", fmtDate(o.created_at, true)]]} />
        </Panel>
      </div>
      <p className="text-xs text-ink-3">{a.disclaimer}</p>
    </div>
  );
}

function Compare({ offers }: { offers: any[] }) {
  const flag = (o: any, code: string) => o.analysis?.flags?.find((f: any) => f.code === code);
  const rows: [string, (o: any) => React.ReactNode][] = [
    ["Annual CTC", (o) => lakh(o.analysis?.ctc?.annual)],
    ["Fixed pay", (o) => inr(o.analysis?.breakdown?.fixed)],
    ["Variable pay", (o) => inr(o.analysis?.breakdown?.variable)],
    ["One-time bonuses", (o) => inr(o.analysis?.breakdown?.one_time)],
    ["In-hand / month (est.)", (o) => <span className="font-semibold text-accent">{inr(o.analysis?.in_hand?.monthly)}</span>],
    ["Service bond", (o) => (flag(o, "service_bond") ? <Badge tone="bad">Yes</Badge> : "None found")],
    ["Notice period", (o) => flag(o, "notice_period")?.title.replace(/^.*?(\d+ days).*$/, "$1") ?? "—"],
    ["High-priority flags", (o) => (o.analysis?.flags ?? []).filter((f: any) => f.severity === "high").length],
    ["Scam risk", (o) => <Badge tone={o.analysis?.scam?.level === "high" ? "bad" : o.analysis?.scam?.level === "medium" ? "warn" : "ok"}>{o.analysis?.scam?.level ?? "—"}</Badge>],
    ["Joining date", (o) => (o.analysis?.joining_date ? fmtDate(o.analysis.joining_date) : "—")],
  ];
  return (
    <Panel title="Side by side" flush>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[32rem] text-sm">
          <thead><tr className="border-b border-line"><th className="px-4 py-2 text-left text-xs font-normal text-ink-3" />{offers.map((o) => <th key={o.id} className="px-4 py-2 text-left font-medium text-ink">{o.company_name || "Offer"}<div className="text-xs font-normal text-ink-3">{o.role_title}</div></th>)}</tr></thead>
          <tbody>{rows.map(([label, f]) => <tr key={label} className="border-b border-line last:border-0"><td className="px-4 py-2 text-ink-3">{label}</td>{offers.map((o) => <td key={o.id} className="num px-4 py-2 text-ink">{f(o)}</td>)}</tr>)}</tbody>
        </table>
      </div>
    </Panel>
  );
}

export default function OffersPage() {
  const q = useApi<any[]>("/student/offers");
  const [sel, setSel] = useState<string | null>(null);
  const [cmp, setCmp] = useState<string[]>([]);
  const [add, setAdd] = useState<{ open: boolean; tab: "upload" | "paste"; text: string; company: string; role: string }>({ open: false, tab: "upload", text: "", company: "", role: "" });
  const close = () => setAdd({ open: false, tab: "upload", text: "", company: "", role: "" });
  const done = { invalidate: ["/student/offers"], success: "Offer analyzed.", onSuccess: (r: any) => { close(); setSel(r.id); } };
  const paste = useAction(() => api.post("/student/offers", { text: add.text, company: add.company || undefined, role: add.role || undefined }), done);
  const upload = useAction((f: File) => api.upload("/student/offers/upload", f, { ...(add.company ? { company: add.company } : {}), ...(add.role ? { role: add.role } : {}) }), done);
  const status = useAction((v: { id: string; status: string }) => api.patch(`/student/offers/${v.id}`, { status: v.status }), { invalidate: ["/student/offers"] });
  const del = useAction((id: string) => api.del(`/student/offers/${id}`), { invalidate: ["/student/offers"], success: "Offer deleted.", onSuccess: (_r, id) => { setSel(null); setCmp((c) => c.filter((x) => x !== id)); } });

  return (
    <>
      <PageHeader
        title="Offer analyzer"
        description="Upload or paste an offer letter to see what the CTC really pays each month and which clauses to question before you sign. The letter is stored encrypted and only you can see it."
        actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setAdd({ ...add, open: true })}>Add an offer</Button>}
      />
      <Query q={q} empty={(d) => !d.length && <EmptyState title="No offers yet" action={<Button variant="primary" onClick={() => setAdd({ ...add, open: true })}>Add an offer</Button>}>Got an offer letter? Add it to see the in-hand salary, bonds, notice period and other clauses explained.</EmptyState>}>
        {(offers) => {
          const current = offers.find((o) => o.id === sel) ?? offers[0];
          const chosen = offers.filter((o) => cmp.includes(o.id));
          return (
            <div className="space-y-6">
              <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {offers.map((o) => {
                  const a = o.analysis ?? {};
                  const high = (a.flags ?? []).filter((f: any) => f.severity === "high").length;
                  return (
                    <div key={o.id} className={`rounded-md border p-4 ${current?.id === o.id ? "border-accent" : "border-line"}`}>
                      <button type="button" className="block w-full text-left" onClick={() => setSel(o.id)}>
                        <div className="font-medium text-ink">{o.company_name || "Unnamed company"}</div>
                        <div className="truncate text-xs text-ink-3">{o.role_title || "Role not found"} · {o.filename || "pasted text"}</div>
                        <div className="mt-2 flex flex-wrap items-baseline gap-x-4 text-sm"><span className="num text-ink">{lakh(a.ctc?.annual)} CTC</span><span className="num text-accent">{inr(a.in_hand?.monthly)}/mo</span></div>
                        <div className="mt-2 flex flex-wrap gap-1">
                          {a.scam?.level === "high" && <Badge tone="bad">Possible scam</Badge>}
                          {high > 0 && <Badge tone="bad">{high} high-priority</Badge>}
                          {!high && a.scam?.level !== "high" && <Badge tone="ok">No major red flags</Badge>}
                        </div>
                      </button>
                      <div className="mt-3 flex items-center justify-between gap-2 border-t border-line pt-3">
                        <Checkbox label="Compare" checked={cmp.includes(o.id)} disabled={!cmp.includes(o.id) && cmp.length >= 3} onChange={(v) => setCmp((c) => (v ? [...c, o.id] : c.filter((x) => x !== o.id)))} />
                        <div className="flex items-center gap-1">
                          <Select aria-label="Decision" className="h-8 py-0 text-xs" value={o.status} onChange={(e) => status.mutate({ id: o.id, status: e.target.value })} options={[{ value: "considering", label: "Considering" }, { value: "accepted", label: "Accepted" }, { value: "declined", label: "Declined" }]} />
                          <Button size="sm" variant="ghost" aria-label="Delete offer" icon={<Trash2 className="size-4" />} onClick={() => confirm("Delete this offer and its letter?") && del.mutate(o.id)} />
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
              {chosen.length >= 2 ? <Compare offers={chosen} /> : offers.length >= 2 && <p className="text-xs text-ink-3">Tick “Compare” on two or three offers to see them side by side.</p>}
              {current && <OfferDetail o={current} />}
            </div>
          );
        }}
      </Query>

      <Modal open={add.open} onClose={close} wide title="Add an offer letter"
        footer={add.tab === "paste" ? <><Button onClick={close}>Cancel</Button><Button variant="primary" disabled={add.text.trim().length < 100} loading={paste.isPending} onClick={() => paste.mutate()}>Analyze</Button></> : <Button onClick={close}>Cancel</Button>}>
        <div className="space-y-4">
          <Tabs tabs={[{ id: "upload", label: "Upload PDF / DOCX" }, { id: "paste", label: "Paste text" }]} value={add.tab} onChange={(tab) => setAdd({ ...add, tab })} />
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Company (optional)" hint="We try to read it from the letter"><Input value={add.company} onChange={(e) => setAdd({ ...add, company: e.target.value })} /></Field>
            <Field label="Role (optional)"><Input value={add.role} onChange={(e) => setAdd({ ...add, role: e.target.value })} /></Field>
          </div>
          {add.tab === "upload" ? (
            <div className="rounded-md border border-dashed border-line p-6 text-center">
              <FileButton accept=".pdf,.docx" loading={upload.isPending} onFile={(f) => upload.mutate(f)}><FileUp className="size-4" />Choose the offer letter</FileButton>
              <p className="mt-2 text-xs text-ink-3">Text-based PDF or DOCX. Scanned images can&apos;t be read; paste the text instead.</p>
            </div>
          ) : (
            <Field label="Offer letter text"><Textarea rows={12} value={add.text} onChange={(e) => setAdd({ ...add, text: e.target.value })} placeholder="Paste the whole letter, including the salary breakup table…" /></Field>
          )}
          <Notice tone="info" title="Your letter stays private">It is encrypted at rest, never shared with agencies or employers, and you can delete it at any time.</Notice>
        </div>
      </Modal>
    </>
  );
}
