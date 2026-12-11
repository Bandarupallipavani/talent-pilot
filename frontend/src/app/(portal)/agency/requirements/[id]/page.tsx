"use client";

import { ArrowLeft, CalendarPlus, Mail, Pencil, Play, Send, ShieldQuestion, Trash2 } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { SL_SETTABLE } from "@/components/agency";
import { Badge, Button, EmptyState, Field, Input, KV, Modal, Notice, PageHeader, Panel, Query, ScoreLegend, ScoreMeter, Select, SkillList, StatusBadge, Table, Td, Th, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize, years } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY_IV = { title: "", scheduled_at: "", duration_minutes: "60", mode: "online", location: "", round_name: "" };

export default function RequirementDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const path = `/agency/requirements/${id}`;
  const req = useApi<any>(path);
  const [eligibleOnly, setEligibleOnly] = useState(false);
  const sl = useApi<any[]>(`${path}/shortlist`, { eligible_only: eligibleOnly || undefined });
  const [sel, setSel] = useState<string[]>([]);
  const [outcome, setOutcome] = useState<any>(null);
  const [iv, setIv] = useState<{ sl: any; f: typeof EMPTY_IV } | null>(null);
  const [del, setDel] = useState(false);
  const [open, setOpen] = useState<string | null>(null);
  const inv = [path, `${path}/shortlist`, "/agency/pipeline", "/agency/dashboard", "/agency/requirements"];

  const match = useAction(() => api.post(`${path}/match`), { invalidate: inv, success: (r: any) => `Ranked ${r.ranked} students — ${r.eligible} meet every mandatory requirement.` });
  const patchSl = useAction(({ sid, status }: { sid: string; status: string }) => api.patch(`/agency/shortlist/${sid}`, { status }), { invalidate: inv, success: "Stage updated." });
  const consent = useAction((sid: string) => api.post(`/agency/shortlist/${sid}/request-consent`), { invalidate: inv, success: "Consent requested — the student decides in their privacy settings." });
  const share = useAction((sid: string) => api.post(`/agency/shortlist/${sid}/send-to-employer`), { invalidate: inv, success: "Shared with the employer in their portal." });
  const outreach = useAction(() => api.post(`${path}/outreach`, { shortlist_ids: sel }), { invalidate: inv, onSuccess: (r: any) => { setOutcome(r); setSel([]); } });
  const followUp = useAction(() => api.post(`${path}/follow-up`), { invalidate: inv, success: "Follow-up drafted — approve it in Email & approvals." });
  const remove = useAction(() => api.del(path), { invalidate: ["/agency/requirements", "/agency/dashboard"], success: "Requirement deleted.", onSuccess: () => router.push("/agency/requirements") });
  const schedule = useAction(() => api.post("/agency/interviews", {
    shortlist_id: iv!.sl.id, title: iv!.f.title, scheduled_at: new Date(iv!.f.scheduled_at).toISOString(), duration_minutes: Number(iv!.f.duration_minutes) || 60,
    mode: iv!.f.mode, location: iv!.f.location || null, round_name: iv!.f.round_name || null,
  }), { invalidate: [...inv, "/agency/interviews"], success: "Interview scheduled — the student has been notified.", onSuccess: () => setIv(null) });

  return (
    <Query q={req}>
      {(r) => {
        const own = !r.from_employer;
        return (
          <>
            <Link href="/agency/requirements" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Requirements</Link>
            <PageHeader
              eyebrow={r.from_employer ? "Employer partner requirement" : r.source === "email" ? "From an HR email" : "Requirement"}
              title={r.title}
              description={<>{r.company?.name ?? "No company"}{r.contact ? ` · ${r.contact.name}` : ""}{r.deadline ? ` · deadline ${fmtDate(r.deadline)}` : ""}</>}
              actions={<>
                <StatusBadge status={r.status} />
                {own && <Link href={`${path}/edit`}><Button icon={<Pencil className="size-4" />}>Edit</Button></Link>}
                {own && <Button variant="ghost" icon={<Trash2 className="size-4" />} onClick={() => setDel(true)} aria-label="Delete requirement" />}
                <Button variant="primary" icon={<Play className="size-4" />} loading={match.isPending} onClick={() => match.mutate()}>Run matching</Button>
              </>}
            />
            <div className="grid gap-6 xl:grid-cols-[1fr_22rem]">
              <div className="min-w-0 space-y-4">
                {outcome && (
                  <Notice tone={outcome.draft_id ? "ok" : "warn"} title={outcome.draft_id ? `Outreach drafted for ${outcome.candidates} candidate(s)` : "No email drafted"}
                    actions={outcome.draft_id && <Link href="/inbox?tab=drafts"><Button size="sm" variant="warn">Review & approve</Button></Link>}>
                    {outcome.blocked?.length > 0 && <>Left out: <ul className="list-disc pl-4">{outcome.blocked.map((b: any) => {
                      const who = sl.data?.find((x) => x.id === b.shortlist_id)?.student.full_name ?? "A candidate";
                      return <li key={b.shortlist_id}>{who} — {b.reason}</li>;
                    })}</ul></>}
                    {outcome.draft_id && " Nothing is sent until someone approves the draft."}
                  </Notice>
                )}
                <Panel
                  title="Ranked candidates"
                  description={<div className="flex flex-wrap items-center gap-3"><span>Students missing a mandatory requirement are marked ineligible and can&apos;t be shared.</span><ScoreLegend /></div>}
                  actions={<Toggle label="Eligible only" checked={eligibleOnly} onChange={setEligibleOnly} />}
                  flush
                >
                  <Query q={sl} empty={(d) => !d.length && <EmptyState title="No candidates ranked yet" action={<Button variant="primary" loading={match.isPending} onClick={() => match.mutate()}>Run matching</Button>}>Matching ranks every student your agency manages against this requirement.</EmptyState>}>
                    {(d) => (
                      <>
                        {own && (
                          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-2/50 px-4 py-2 text-sm">
                            <span className="text-ink-3">{sel.length ? `${sel.length} selected` : "Select consented candidates to email the HR contact"}</span>
                            <div className="flex gap-2">
                              <Button size="sm" variant="ghost" icon={<Mail className="size-3.5" />} disabled={!r.contact} title={r.contact ? undefined : "Add an HR contact to this requirement first"} loading={followUp.isPending} onClick={() => followUp.mutate()}>Draft follow-up</Button>
                              <Button size="sm" variant="primary" icon={<Send className="size-3.5" />} disabled={!sel.length || !r.contact} loading={outreach.isPending} onClick={() => outreach.mutate()}>Draft outreach email</Button>
                            </div>
                          </div>
                        )}
                        <Table>
                          <thead><tr>{own && <Th className="w-8"><span className="sr-only">Select</span></Th>}<Th className="w-10 text-right">#</Th><Th>Candidate</Th><Th>Match</Th><Th>Eligibility</Th><Th>Stage</Th><Th className="text-right">Actions</Th></tr></thead>
                          <tbody>
                            {d.map((x) => {
                              const consentOk = ["consent_granted", "sent_to_employer", "employer_review", "interview", "selected", "placed"].includes(x.status);
                              return (
                                <tr key={x.id} className={x.eligible ? "" : "bg-bad-soft/20"}>
                                  {own && <Td><input type="checkbox" aria-label={`Select ${x.student.full_name}`} disabled={!x.eligible || !consentOk} checked={sel.includes(x.id)} onChange={(e) => setSel(e.target.checked ? [...sel, x.id] : sel.filter((s) => s !== x.id))} /></Td>}
                                  <Td className="num text-right text-ink-3">{x.rank}</Td>
                                  <Td>
                                    <Link href={`/agency/students/${x.student_id}`} className="font-medium text-ink hover:text-accent hover:underline">{x.student.full_name}</Link>
                                    <div className="text-xs text-ink-3">{x.student.headline || "—"} · {years(x.student.experience_months)}</div>
                                    <button type="button" className="text-xs text-accent hover:underline" onClick={() => setOpen(open === x.id ? null : x.id)}>{open === x.id ? "Hide" : "Why"}</button>
                                    {open === x.id && (
                                      <div className="mt-2 space-y-2 text-xs">
                                        <ul className="list-disc space-y-0.5 pl-4 text-ink-2">{x.explanation?.map((e: string, i: number) => <li key={i}>{e}</li>)}</ul>
                                        <div><span className="text-ink-3">Has: </span><SkillList skills={x.breakdown?.matched_skills} tone="ok" max={12} /></div>
                                        {(x.breakdown?.missing_required?.length ?? 0) > 0 && <div><span className="text-ink-3">Missing required: </span><SkillList skills={x.breakdown.missing_required} tone="bad" /></div>}
                                      </div>
                                    )}
                                  </Td>
                                  <Td className="w-48"><ScoreMeter compact m={{ ...x.breakdown, overall: x.score }} /></Td>
                                  <Td className="max-w-56">{x.eligible ? <Badge tone="ok">Eligible</Badge> : <><Badge tone="bad">Not eligible</Badge><ul className="mt-1 text-xs text-bad">{x.mandatory_gaps.map((g: string, i: number) => <li key={i}>{g}</li>)}</ul></>}</Td>
                                  <Td>
                                    {x.eligible ? (
                                      <Select aria-label="Stage" className="h-7 w-40 text-xs" value={x.status} onChange={(e) => patchSl.mutate({ sid: x.id, status: e.target.value })}
                                        options={SL_SETTABLE.includes(x.status) ? SL_SETTABLE : [{ value: x.status, label: humanize(x.status) }, ...SL_SETTABLE.map((s) => ({ value: s, label: humanize(s) }))]} />
                                    ) : <StatusBadge status={x.status} />}
                                  </Td>
                                  <Td>
                                    <div className="flex justify-end gap-1">
                                      {x.eligible && ["matched", "agency_review", "withdrawn"].includes(x.status) && <Button size="sm" icon={<ShieldQuestion className="size-3.5" />} loading={consent.isPending && consent.variables === x.id} onClick={() => consent.mutate(x.id)}>Ask consent</Button>}
                                      {x.status === "consent_requested" && <span className="text-xs text-ink-3">Awaiting student</span>}
                                      {r.from_employer && x.status === "consent_granted" && <Button size="sm" variant="primary" loading={share.isPending && share.variables === x.id} onClick={() => share.mutate(x.id)}>Share with employer</Button>}
                                      {x.eligible && consentOk && <Button size="sm" variant="ghost" icon={<CalendarPlus className="size-3.5" />} onClick={() => setIv({ sl: x, f: { ...EMPTY_IV, title: `${r.title} interview` } })} aria-label="Schedule interview" title="Schedule interview" />}
                                    </div>
                                  </Td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </Table>
                      </>
                    )}
                  </Query>
                </Panel>
              </div>
              <div className="space-y-6">
                <Panel title="Criteria">
                  <KV rows={[
                    ["Required", <SkillList key="r" skills={r.required_skills} max={30} />],
                    ["Preferred", <SkillList key="p" skills={r.preferred_skills} max={30} />],
                    ["Degree", r.min_degree ? `${humanize(r.min_degree)}${r.fields_of_study?.length ? ` in ${r.fields_of_study.join(", ")}` : ""}` : "Any"],
                    ["Experience", r.min_experience_years != null ? `${r.min_experience_years}${r.max_experience_years != null ? `–${r.max_experience_years}` : "+"} yrs` : "Any"],
                    ["Location", [r.locations?.join(", "), r.work_mode && humanize(r.work_mode)].filter(Boolean).join(" · ") || "—"],
                    ["Openings", r.openings],
                    ["Salary", r.salary_text || "—"],
                  ]} />
                  {r.other_criteria?.length > 0 && <ul className="mt-3 list-disc space-y-0.5 pl-4 text-xs text-ink-2">{r.other_criteria.map((c: string, i: number) => <li key={i}>{c}</li>)}</ul>}
                </Panel>
                {r.contact && <Panel title="HR contact"><KV rows={[["Name", r.contact.name], ["Email", r.contact.email], ["Title", r.contact.title || "—"], ["Last contacted", r.contact.last_contacted_at ? fmtDate(r.contact.last_contacted_at) : "Never"]]} /></Panel>}
                <Panel title="Emails for this requirement" actions={<Link href="/inbox?tab=drafts" className="text-sm text-accent hover:underline">Approvals</Link>}>
                  {r.drafts.length ? <ul className="space-y-2 text-sm">{r.drafts.map((x: any) => <li key={x.id} className="flex items-start justify-between gap-2"><span className="min-w-0"><span className="block truncate text-ink">{x.subject}</span><span className="text-xs text-ink-3">{humanize(x.kind)} · {fmtDate(x.created_at)}</span></span><StatusBadge status={x.status} /></li>)}</ul> : <p className="text-sm text-ink-3">None yet.</p>}
                </Panel>
                {r.raw_text && <Panel title="Original text"><div className="prose-plain max-h-80 overflow-auto text-xs text-ink-2">{r.raw_text}</div></Panel>}
              </div>
            </div>

            <Modal open={del} onClose={() => setDel(false)} title="Delete this requirement?" footer={<><Button onClick={() => setDel(false)}>Cancel</Button><Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()}>Delete</Button></>}>
              <p className="text-sm text-ink-2">The requirement and its ranked shortlist are removed. Emails already sent are unaffected.</p>
            </Modal>
            <Modal open={!!iv} onClose={() => setIv(null)} title={`Schedule interview — ${iv?.sl.student.full_name ?? ""}`} footer={<><Button onClick={() => setIv(null)}>Cancel</Button><Button variant="primary" disabled={!iv?.f.title || !iv?.f.scheduled_at} loading={schedule.isPending} onClick={() => schedule.mutate()}>Schedule</Button></>}>
              {iv && (
                <div className="grid gap-3">
                  <Field label="Title"><Input value={iv.f.title} onChange={(e) => setIv({ ...iv, f: { ...iv.f, title: e.target.value } })} /></Field>
                  <div className="grid grid-cols-2 gap-3">
                    <Field label="Date & time"><Input type="datetime-local" value={iv.f.scheduled_at} onChange={(e) => setIv({ ...iv, f: { ...iv.f, scheduled_at: e.target.value } })} /></Field>
                    <Field label="Duration (min)"><Input type="number" min={15} step={15} value={iv.f.duration_minutes} onChange={(e) => setIv({ ...iv, f: { ...iv.f, duration_minutes: e.target.value } })} /></Field>
                    <Field label="Mode"><Select value={iv.f.mode} onChange={(e) => setIv({ ...iv, f: { ...iv.f, mode: e.target.value } })} options={["online", "onsite", "phone"]} /></Field>
                    <Field label="Round"><Input value={iv.f.round_name} onChange={(e) => setIv({ ...iv, f: { ...iv.f, round_name: e.target.value } })} placeholder="Technical 1" /></Field>
                  </div>
                  <Field label="Location or meeting link"><Input value={iv.f.location} onChange={(e) => setIv({ ...iv, f: { ...iv.f, location: e.target.value } })} /></Field>
                </div>
              )}
            </Modal>
          </>
        );
      }}
    </Query>
  );
}
