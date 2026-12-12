"use client";

import { ArrowLeft, Check, ExternalLink, Paperclip, Wand2, X } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { VersionDownloads } from "@/components/ats";
import { useExtensionPresence } from "@/components/extension";
import { DebriefPanel } from "@/components/insights";
import { JobMeta } from "@/components/jobs";
import { Badge, Button, Field, Input, KV, Modal, Notice, PageHeader, Panel, Query, Select, StatusBadge, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const SOURCE: Record<string, { label: string; tone: "ok" | "warn" | "info" | "neutral" }> = {
  profile: { label: "From your profile", tone: "ok" },
  drafted: { label: "Drafted — review it", tone: "info" },
  you: { label: "Your answer", tone: "ok" },
  needs_you: { label: "Needs your answer", tone: "warn" },
  optional: { label: "Optional", tone: "neutral" },
  file: { label: "Attached automatically", tone: "ok" },
};
const unanswered = (xs: any[]) => xs.filter((x) => x.required && x.type !== "file" && !String(x.answer ?? "").trim());

const NEXT_STAGES = ["under_review", "shortlisted", "interview_scheduled", "selected", "offer_received", "joined", "rejected", "withdrawn"];

export default function ApplicationDetail() {
  const { id } = useParams<{ id: string }>();
  const path = `/student/applications/${id}`;
  const q = useApi<any>(path);
  const inv = [path, "/student/applications", "/student/dashboard"];
  const [cover, setCover] = useState("");
  const [answers, setAnswers] = useState<any[]>([]);
  const [ref, setRef] = useState("");
  const [stage, setStage] = useState("under_review");
  const [stageNote, setStageNote] = useState("");
  const [ivOpen, setIvOpen] = useState(false);
  const [iv, setIv] = useState({ title: "", scheduled_at: "", mode: "online", location: "", round_name: "" });
  const [confirmApprove, setConfirmApprove] = useState(false);
  const presence = useExtensionPresence();

  useEffect(() => {
    if (q.data) {
      setCover(q.data.cover_letter ?? "");
      setAnswers(q.data.answers ?? []);
    }
  }, [q.data?.id, q.data?.updated_at]); // eslint-disable-line react-hooks/exhaustive-deps

  const saveDraft = useAction(() => api.patch(path, { cover_letter: cover, answers }), { invalidate: inv, success: "Saved." });
  const approve = useAction(async () => {
    await api.patch(path, { cover_letter: cover, answers });
    return api.post(`${path}/approve`);
  }, { invalidate: inv, success: "Approved. Now submit it on the employer's site and record the confirmation.", onSuccess: () => setConfirmApprove(false) });
  const decline = useAction(() => api.post(`${path}/decline`), { invalidate: inv, success: "Declined — the application was withdrawn." });
  const submitted = useAction(() => api.post(`${path}/submitted`, { confirmation_ref: ref || null }), { invalidate: inv, success: "Marked as submitted." });
  const setStageA = useAction(() => api.post(`${path}/stage`, { status: stage, note: stageNote || null }), { invalidate: inv, success: "Stage updated.", onSuccess: () => setStageNote("") });
  const addIv = useAction(() => api.post(`${path}/interviews`, { ...iv, scheduled_at: new Date(iv.scheduled_at).toISOString(), location: iv.location || null, round_name: iv.round_name || null }), {
    invalidate: [...inv, "/student/interviews"], success: "Interview added — you'll get a reminder 24 hours before.", onSuccess: () => setIvOpen(false),
  });

  return (
    <Query q={q}>
      {(a) => {
        const pending = a.approval_status === "pending";
        const approved = a.approval_status === "approved";
        const editable = pending || a.approval_status === "not_requested";
        const todo = unanswered(answers);
        const ats = a.form_schema?.ats as string | undefined;
        const applyUrl = a.job.apply_url || a.job.url;
        return (
          <>
            <Link href="/student/applications" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Applications</Link>
            <PageHeader
              eyebrow="Application"
              title={`${a.job.title}`}
              description={<JobMeta job={a.job} />}
              actions={<><StatusBadge status={a.status} /><StatusBadge status={a.approval_status} label={`Approval: ${humanize(a.approval_status)}`} /></>}
            />

            <div className="mb-6 space-y-2">
              {pending && (
                <Notice
                  title="Review and approve before anything is submitted"
                  actions={<>
                    <Button variant="danger" icon={<X className="size-4" />} loading={decline.isPending} onClick={() => decline.mutate()}>Decline</Button>
                    <Button variant="warn" icon={<Check className="size-4" />} disabled={todo.length > 0} title={todo.length ? "Answer the required questions first" : undefined} onClick={() => setConfirmApprove(true)}>Approve</Button>
                  </>}
                >
                  Check the tailored resume, cover letter and answers below. You can edit them first.
                  {todo.length > 0 && <div className="mt-1 font-medium">{todo.length} required question{todo.length === 1 ? "" : "s"} on the employer&apos;s form need{todo.length === 1 ? "s" : ""} your answer before you can approve.</div>}
                </Notice>
              )}
              {approved && !a.submitted_at && (
                <Notice tone="info" title="Approved — submit it on the employer's site">
                  {presence
                    ? <>Click <b>Open &amp; autofill</b>: the TalentPilot extension fills the employer&apos;s form{ats ? ` (${ats === "greenhouse" ? "Greenhouse" : "Lever"})` : ""} with your approved answers and attaches the tailored resume. Check it, complete any CAPTCHA and click Submit yourself — the application is marked as applied when the employer&apos;s confirmation page loads.</>
                    : <>Open the employer&apos;s application page, use the tailored resume and text below, then record the confirmation here. To have the form filled for you, <a className="text-accent underline" href="/settings?tab=extension">install the TalentPilot extension</a>.</>}
                  <div className="mt-3 flex flex-wrap items-end gap-2">
                    {applyUrl && presence && <a href={`${applyUrl.split("#")[0]}#tp-apply=${a.id}`} target="_blank" rel="noopener nofollow"><Button variant="primary" icon={<Wand2 className="size-4" />}>Open &amp; autofill</Button></a>}
                    {applyUrl && <a href={applyUrl} target="_blank" rel="noopener noreferrer nofollow"><Button icon={<ExternalLink className="size-4" />}>{presence ? "Open without filling" : "Open application page"}</Button></a>}
                    <div className="w-64"><Input placeholder="Confirmation / reference no. (optional)" value={ref} onChange={(e) => setRef(e.target.value)} aria-label="Confirmation reference" /></div>
                    <Button variant="primary" loading={submitted.isPending} onClick={() => submitted.mutate()}>I&apos;ve submitted it</Button>
                  </div>
                </Notice>
              )}
              {a.eligibility && !a.eligibility.eligible && (
                <Notice tone="bad" title="You don't meet every mandatory requirement">
                  <ul className="list-disc pl-4">{(a.eligibility.gaps ?? []).map((g: string, i: number) => <li key={i}>{g}</li>)}</ul>
                </Notice>
              )}
              {a.missing_info?.length > 0 && <Notice tone="warn" title="Information the employer may ask for">{a.missing_info.join(" · ")}</Notice>}
            </div>

            <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
              <div className="min-w-0 space-y-6">
                {a.status === "rejected" && <DebriefPanel applicationId={a.id} />}
                <Panel title="Cover letter" description="Written only from facts in your profile" actions={editable && <Button size="sm" loading={saveDraft.isPending} onClick={() => saveDraft.mutate()}>Save edits</Button>}>
                  <Textarea className="min-h-64" value={cover} readOnly={!editable} onChange={(e) => setCover(e.target.value)} aria-label="Cover letter" />
                </Panel>
                {answers.length > 0 && (
                  <Panel
                    title={ats ? "The employer's application form" : "Application questions"}
                    description={ats
                      ? `Read from the live ${ats === "greenhouse" ? "Greenhouse" : "Lever"} form. The agent fills only what your profile shows and never guesses legal, salary or demographic answers.`
                      : "Blank answers need your input — the agent doesn't guess"}
                    actions={editable && <Button size="sm" loading={saveDraft.isPending} onClick={() => saveDraft.mutate()}>Save answers</Button>}
                  >
                    <div className="space-y-4">
                      {answers.map((x, i) => {
                        const set = (v: string) => setAnswers(answers.map((y, j) => (j === i ? { ...y, answer: v } : y)));
                        const src = SOURCE[x.source] ?? null;
                        const missing = x.required && x.type !== "file" && !String(x.answer ?? "").trim();
                        return (
                          <div key={x.key ?? i} className={missing ? "rounded-md border-l-4 border-l-warn pl-3" : undefined}>
                            <div className="mb-1 flex flex-wrap items-center gap-2 text-sm">
                              <span className="font-medium text-ink">{x.question}{x.required && <span className="text-bad" aria-label="required"> *</span>}</span>
                              {src && <Badge tone={src.tone}>{src.label}</Badge>}
                            </div>
                            {x.type === "file" ? (
                              <p className="flex items-center gap-1.5 text-sm text-ink-2"><Paperclip className="size-4 text-ink-3" />{x.answer || "Attach it yourself on the form"}</p>
                            ) : (x.type === "select" || x.type === "radio") && x.options?.length ? (
                              <Select aria-label={x.question} disabled={!editable} value={x.answer ?? ""} onChange={(e) => set(e.target.value)}
                                options={[{ value: "", label: "Choose…" }, ...x.options.map((o: string) => ({ value: o, label: o }))]} />
                            ) : x.type === "text" ? (
                              <Input aria-label={x.question} readOnly={!editable} value={x.answer ?? ""} onChange={(e) => set(e.target.value)} />
                            ) : (
                              <Textarea aria-label={x.question} className="min-h-16" readOnly={!editable} value={x.answer ?? ""} onChange={(e) => set(e.target.value)} />
                            )}
                            {(x.type === "multiselect" || x.type === "checkbox") && x.options?.length > 0 && <p className="mt-1 text-xs text-ink-3">Options: {x.options.join(" · ")} (separate several with commas)</p>}
                            {x.note && <p className="mt-1 text-xs text-ink-3">{x.note}</p>}
                          </div>
                        );
                      })}
                      {a.form_schema?.voluntary_sections > 0 && <p className="text-xs text-ink-3">The form also has voluntary demographic or compliance questions. TalentPilot leaves those entirely to you.</p>}
                    </div>
                  </Panel>
                )}
                {(a.submitted_at || ["applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received"].includes(a.status)) && (
                  <Panel title="Update progress" description="Record what the employer tells you; the HR email agent also detects updates automatically when your inbox is connected.">
                    <div className="flex flex-wrap items-end gap-2">
                      <Field label="New stage" className="w-56"><Select value={stage} onChange={(e) => setStage(e.target.value)} options={NEXT_STAGES} /></Field>
                      <Field label="Note" className="min-w-48 flex-1"><Input value={stageNote} onChange={(e) => setStageNote(e.target.value)} /></Field>
                      <Button loading={setStageA.isPending} onClick={() => setStageA.mutate()}>Update</Button>
                      <Button variant="ghost" onClick={() => setIvOpen(true)}>Add interview</Button>
                    </div>
                  </Panel>
                )}
              </div>

              <div className="space-y-6">
                <Panel title="Resume to use" flush bodyClass="px-4">
                  {a.resume_version ? <VersionDownloads v={a.resume_version} /> : <p className="py-3 text-sm text-ink-3">Your primary resume.</p>}
                </Panel>
                <Panel title="Details">
                  <KV rows={[
                    ["Method", a.submission_method === "guided_manual" ? "You submit on the employer site" : a.submission_method === "extension_assisted" ? "Filled by the extension, submitted by you" : humanize(a.submission_method)],
                    ["Approved", a.approved_at ? fmtDate(a.approved_at, true) : "—"],
                    ["Submitted", a.submitted_at ? fmtDate(a.submitted_at, true) : "—"],
                    ["Reference", a.confirmation_ref ? <span className="num">{a.confirmation_ref}</span> : "—"],
                  ]} />
                </Panel>
                {a.interviews?.length > 0 && (
                  <Panel title="Interviews">
                    <ul className="space-y-2 text-sm">{a.interviews.map((x: any) => <li key={x.id}><div className="font-medium text-ink">{x.title}</div><div className="text-xs text-ink-3">{fmtDate(x.scheduled_at, true)} · {humanize(x.mode)}{x.location ? ` · ${x.location}` : ""}</div></li>)}</ul>
                  </Panel>
                )}
                <Panel title="Timeline">
                  <ol className="relative space-y-3 border-l border-line pl-4 text-sm">
                    {a.history?.map((h: any) => (
                      <li key={h.id}>
                        <span className="absolute -left-[5px] mt-1.5 size-2.5 rounded-full border-2 border-surface bg-accent" />
                        <div className="font-medium text-ink">{humanize(h.to_status)}</div>
                        <div className="text-xs text-ink-3">{fmtDate(h.at, true)}{h.actor_agent ? ` · ${humanize(h.actor_agent)} agent` : h.actor_user_id ? " · you" : ""}</div>
                        {h.note && <div className="text-xs text-ink-2">{h.note}</div>}
                      </li>
                    ))}
                  </ol>
                </Panel>
              </div>
            </div>

            <Modal open={confirmApprove} onClose={() => setConfirmApprove(false)} title="Approve this application?" footer={<><Button onClick={() => setConfirmApprove(false)}>Cancel</Button><Button variant="warn" loading={approve.isPending} onClick={() => approve.mutate()}>Approve</Button></>}>
              <p className="text-sm text-ink-2">You confirm the resume, cover letter and answers are accurate and that you want to apply to <strong>{a.job.title}</strong> at <strong>{a.job.company_name}</strong>. Your edits will be saved first.</p>
            </Modal>
            <Modal open={ivOpen} onClose={() => setIvOpen(false)} title="Add an interview" footer={<><Button onClick={() => setIvOpen(false)}>Cancel</Button><Button variant="primary" disabled={!iv.title || !iv.scheduled_at} loading={addIv.isPending} onClick={() => addIv.mutate()}>Add</Button></>}>
              <div className="grid gap-3">
                <Field label="Title"><Input value={iv.title} onChange={(e) => setIv({ ...iv, title: e.target.value })} placeholder="Technical interview" /></Field>
                <Field label="Date & time"><Input type="datetime-local" value={iv.scheduled_at} onChange={(e) => setIv({ ...iv, scheduled_at: e.target.value })} /></Field>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Mode"><Select value={iv.mode} onChange={(e) => setIv({ ...iv, mode: e.target.value })} options={["online", "onsite", "phone"]} /></Field>
                  <Field label="Round"><Input value={iv.round_name} onChange={(e) => setIv({ ...iv, round_name: e.target.value })} placeholder="Round 1" /></Field>
                </div>
                <Field label="Location or meeting link"><Input value={iv.location} onChange={(e) => setIv({ ...iv, location: e.target.value })} /></Field>
              </div>
            </Modal>
          </>
        );
      }}
    </Query>
  );
}
