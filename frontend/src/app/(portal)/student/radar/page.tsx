"use client";

import { CalendarDays, Check, Download, ExternalLink, Pencil, Plus, RotateCcw, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

const GROUPS: { key: string; title: string }[] = [
  { key: "overdue", title: "Overdue" },
  { key: "today", title: "Today" },
  { key: "this_week", title: "Next 7 days" },
  { key: "next_week", title: "The week after" },
  { key: "later", title: "Later" },
  { key: "done", title: "Done" },
];
const KIND_TONE: Record<string, "bad" | "warn" | "info" | "accent" | "ok" | "neutral"> = {
  application: "accent", closing_soon: "warn", interview: "info", test: "info", drive: "accent", offer: "bad", joining: "ok", document: "neutral", other: "neutral",
};
const SOURCE: Record<string, string> = { you: "Added by you", platform: "From your applications and matches", inbox: "Found in your inbox" };
const TZ = "Asia/Kolkata";

function when(iso: string, allDay: boolean) {
  const d = new Date(iso);
  const day = d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", timeZone: TZ });
  return allDay ? day : `${day}, ${d.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit", timeZone: TZ })}`;
}

function left(iso: string, now: number) {
  const h = (new Date(iso).getTime() - now) / 3_600_000;
  if (h < 0) return null;
  if (h < 24) return `${Math.max(1, Math.round(h))}h left`;
  return `${Math.round(h / 24)}d left`;
}

/** yyyy-mm-dd and HH:MM in India time, for the edit form. */
function localParts(iso: string) {
  const d = new Date(iso);
  const date = d.toLocaleDateString("en-CA", { timeZone: TZ });
  const time = d.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit", hour12: false, timeZone: TZ });
  return { date, time };
}

type Form = { id?: string; title: string; kind: string; due_date: string; due_time: string; notes: string; link: string };
const EMPTY: Form = { title: "", kind: "test", due_date: "", due_time: "", notes: "", link: "" };

export default function RadarPage() {
  const q = useApi<any>("/student/radar");
  const [form, setForm] = useState<Form | null>(null);
  const [showDone, setShowDone] = useState(false);
  const inv = { invalidate: ["/student/radar"] };
  const save = useAction((f: Form) => {
    const body: any = { title: f.title, kind: f.kind, due_date: f.due_date, due_time: f.due_time || null, notes: f.notes || null, link: f.link || null };
    if (!f.id) return api.post("/student/deadlines", body);
    return api.patch(`/student/deadlines/${f.id}`, { ...body, all_day: !f.due_time });
  }, { ...inv, success: "Saved.", onSuccess: () => setForm(null) });
  const done = useAction((v: { id: string; done: boolean }) => api.patch(`/student/deadlines/${v.id}`, { done: v.done }), inv);
  const del = useAction((id: string) => api.del(`/student/deadlines/${id}`), { ...inv, success: "Deleted." });

  return (
    <>
      <PageHeader
        title="Deadline radar"
        description="Every date you need to act on: application closing dates, tests, interviews (including invites found in your inbox), offer deadlines and joining days. You get reminders 3 days and 1 day before, and a summary every Monday morning."
        actions={<>
          <Button icon={<Download className="size-4" />} onClick={() => api.download("/student/radar.ics", undefined, "talentpilot-deadlines.ics")}>Add to calendar (.ics)</Button>
          <Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Add a date</Button>
        </>}
      />
      <Query q={q} empty={(d) => !d.items.length && (
        <EmptyState icon={<CalendarDays className="size-6" />} title="Nothing on the radar yet" action={<Button variant="primary" onClick={() => setForm({ ...EMPTY })}>Add a date</Button>}>
          Dates appear here automatically when you prepare applications, schedule interviews or add offers. Add campus drives, tests and document deadlines yourself.
        </EmptyState>
      )}>
        {(d) => {
          const now = new Date(d.now).getTime();
          const by: Record<string, any[]> = {};
          d.items.forEach((it: any) => (by[it.bucket] ??= []).push(it));
          const urgent = (d.counts.overdue ?? 0) + (d.counts.today ?? 0);
          return (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {[["Overdue", d.counts.overdue ?? 0, "text-bad"], ["Today", d.counts.today ?? 0, "text-warn"], ["Next 7 days", d.counts.this_week ?? 0, "text-ink"], ["Later", (d.counts.next_week ?? 0) + (d.counts.later ?? 0), "text-ink"]].map(([label, n, c]) => (
                  <div key={label as string} className="rounded-md border border-line bg-surface p-3">
                    <div className="text-xs text-ink-3">{label}</div>
                    <div className={`num font-display text-2xl font-bold ${n ? c : "text-ink-3"}`}>{n}</div>
                  </div>
                ))}
              </div>
              {urgent > 0 && <p className="text-sm text-ink-2">{urgent} item{urgent > 1 ? "s need" : " needs"} attention today.</p>}
              {GROUPS.filter((g) => by[g.key]?.length && (g.key !== "done" || showDone)).map((g) => (
                <Panel key={g.key} title={g.title} flush>
                  <ul>
                    {by[g.key].map((it: any) => {
                      const id = it.key.startsWith("custom:") ? it.key.slice(7) : null;
                      const rem = left(it.due_at, now);
                      return (
                        <li key={it.key} className={`flex flex-wrap items-start gap-3 border-b border-line px-4 py-3 last:border-0 ${it.done ? "opacity-60" : ""}`}>
                          <div className="w-28 shrink-0">
                            <div className={`num text-sm font-medium ${g.key === "overdue" ? "text-bad" : "text-ink"}`}>{when(it.due_at, it.all_day)}</div>
                            {!it.done && rem && <div className="text-xs text-ink-3">{rem}</div>}
                          </div>
                          <div className="min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2">
                              {it.link?.startsWith("/") ? <Link href={it.link} className={`font-medium text-ink hover:text-accent hover:underline ${it.done ? "line-through" : ""}`}>{it.title}</Link>
                                : <span className={`font-medium text-ink ${it.done ? "line-through" : ""}`}>{it.title}</span>}
                              <Badge tone={KIND_TONE[it.kind] ?? "neutral"}>{it.kind_label}</Badge>
                            </div>
                            <div className="mt-0.5 text-xs text-ink-3">{[it.subtitle, SOURCE[it.source]].filter(Boolean).join(" · ")}</div>
                            {it.notes && <p className="mt-1 whitespace-pre-line text-sm text-ink-2">{it.notes}</p>}
                          </div>
                          <div className="flex items-center gap-1">
                            {it.link && !it.link.startsWith("/") && <a href={it.link} target="_blank" rel="noopener noreferrer nofollow"><Button size="sm" variant="ghost" aria-label="Open link" icon={<ExternalLink className="size-4" />} /></a>}
                            {id && <>
                              <Button size="sm" variant="ghost" aria-label={it.done ? "Mark not done" : "Mark done"} icon={it.done ? <RotateCcw className="size-4" /> : <Check className="size-4" />} onClick={() => done.mutate({ id, done: !it.done })} />
                              <Button size="sm" variant="ghost" aria-label="Edit" icon={<Pencil className="size-4" />} onClick={() => {
                                const p = localParts(it.due_at);
                                setForm({ id, title: it.title, kind: it.kind, due_date: p.date, due_time: it.all_day ? "" : p.time, notes: it.notes ?? "", link: it.link ?? "" });
                              }} />
                              <Button size="sm" variant="ghost" aria-label="Delete" icon={<Trash2 className="size-4" />} onClick={() => confirm("Delete this date?") && del.mutate(id)} />
                            </>}
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                </Panel>
              ))}
              {(d.counts.done ?? 0) > 0 && (
                <Button size="sm" variant="ghost" onClick={() => setShowDone((s) => !s)}>{showDone ? "Hide" : "Show"} {d.counts.done} done</Button>
              )}
              <p className="text-xs text-ink-3">Times are India time. Dates read from job postings and emails can be wrong; check the source before you rely on them.</p>
            </div>
          );
        }}
      </Query>

      <Modal open={!!form} onClose={() => setForm(null)} title={form?.id ? "Edit date" : "Add a date"}
        footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.title.trim() || !form?.due_date} loading={save.isPending} onClick={() => form && save.mutate(form)}>Save</Button></>}>
        {form && (
          <div className="space-y-4">
            <Field label="What is it?"><Input value={form.title} maxLength={300} placeholder="e.g. TCS NQT registration closes" onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            <Field label="Type">
              <Select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })} options={Object.entries(q.data?.kinds ?? {}).map(([value, label]) => ({ value, label: label as string }))} />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Date"><Input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} /></Field>
              <Field label="Time (optional)" hint="India time. Leave empty for all day."><Input type="time" value={form.due_time} onChange={(e) => setForm({ ...form, due_time: e.target.value })} /></Field>
            </div>
            <Field label="Link (optional)"><Input type="url" value={form.link} placeholder="https://" onChange={(e) => setForm({ ...form, link: e.target.value })} /></Field>
            <Field label="Notes (optional)"><Textarea rows={3} value={form.notes} maxLength={4000} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </>
  );
}
