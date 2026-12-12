"use client";

import { ArrowLeft, CalendarPlus, Pencil, Share2 } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { EvidenceCard, type Evidence } from "@/components/trust";
import { Badge, Button, EmptyState, Field, Input, KV, Modal, PageHeader, Panel, Query, ScoreMeter, Select, SkillList, StatusBadge, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY_IV = { title: "", scheduled_at: "", duration_minutes: "60", mode: "online", location: "", round_name: "" };

function Candidate({ c, onSchedule, inv }: { c: any; onSchedule: () => void; inv: string[] }) {
  const [fb, setFb] = useState(c.employer_feedback ?? "");
  const decide = useAction((status: string) => api.post(`/employer/candidates/${c.shortlist_id}/decision`, { status, feedback: fb || null }), {
    invalidate: inv, success: (r: any) => (r.ok ? "Decision recorded — the agency has been notified." : null),
  });
  const p = c.profile;
  return (
    <Panel
      title={<span className="flex items-center gap-2">{p.full_name ?? "Candidate"} <StatusBadge status={c.status} /></span>}
      description={<>{p.headline ?? ""}{p.headline ? " · " : ""}via {c.agency}</>}
      actions={<div className="w-44"><ScoreMeter compact m={{ ...c.breakdown, overall: c.score }} /></div>}
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="space-y-3 text-sm">
          <div><div className="mb-1 text-xs text-ink-3">Skills</div><SkillList skills={p.skills} max={24} /></div>
          {p.education?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Education</div>{p.education.map((e: any, i: number) => <div key={i} className="text-ink">{e.degree || humanize(e.degree_level ?? "")}{e.field ? ` — ${e.field}` : ""} <span className="text-ink-3">· {e.institution}{e.end_year ? ` · ${e.end_year}` : ""}</span></div>)}</div>}
          {p.experience?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Experience</div>{p.experience.map((e: any, i: number) => <div key={i} className="text-ink">{e.title}{e.company ? ` · ${e.company}` : ""} <span className="num text-ink-3">{e.months ? `${e.months} mo` : ""}</span></div>)}</div>}
          {p.projects?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Projects</div>{p.projects.map((x: any, i: number) => <div key={i} className="text-ink">{x.name} <span className="text-xs text-ink-3">{x.technologies?.join(" · ")}</span></div>)}</div>}
          {p.certifications?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Certifications</div><SkillList skills={p.certifications.map((x: any) => x.name)} /></div>}
          {c.skill_evidence?.length > 0 && (
            <div>
              <div className="mb-1 text-xs text-ink-3">Verified skill evidence <span className="text-ink-3">(signed InterviewForge results the candidate chose to share)</span></div>
              <div className="space-y-2">{c.skill_evidence.map((e: Evidence) => <EvidenceCard key={e.id} e={e} actions={<a href={`/verify/${e.id}`} target="_blank" rel="noopener noreferrer" className="text-xs text-accent hover:underline">Open verification page</a>} />)}</div>
            </div>
          )}
        </div>
        <div className="space-y-3 text-sm">
          <div><div className="mb-1 text-xs text-ink-3">Why this candidate</div><ul className="list-disc space-y-0.5 pl-4 text-ink-2">{c.explanation?.map((e: string, i: number) => <li key={i}>{e}</li>)}</ul></div>
          <Field label="Feedback to the agency"><Textarea className="min-h-16" value={fb} onChange={(e) => setFb(e.target.value)} /></Field>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="ghost" loading={decide.isPending && decide.variables === "employer_review"} onClick={() => decide.mutate("employer_review")}>Under review</Button>
            <Button size="sm" icon={<CalendarPlus className="size-3.5" />} onClick={onSchedule}>Schedule interview</Button>
            <Button size="sm" variant="danger" loading={decide.isPending && decide.variables === "rejected"} onClick={() => decide.mutate("rejected")}>Reject</Button>
            <Button size="sm" variant="primary" loading={decide.isPending && decide.variables === "selected"} onClick={() => decide.mutate("selected")}>Select</Button>
          </div>
          <p className="text-xs text-ink-3">Contact details aren&apos;t shared; the agency coordinates with the candidate.</p>
        </div>
      </div>
    </Panel>
  );
}

export default function EmployerRequirement() {
  const { id } = useParams<{ id: string }>();
  const path = `/employer/requirements/${id}`;
  const q = useApi<any>(path);
  const cands = useApi<any[]>(`${path}/candidates`);
  const [shareOpen, setShareOpen] = useState(false);
  const [agQ, setAgQ] = useState("");
  const [agId, setAgId] = useState("");
  const agencies = useApi<any[]>(shareOpen ? "/employer/agencies" : null, { q: agQ || undefined });
  const [iv, setIv] = useState<{ c: any; f: typeof EMPTY_IV } | null>(null);
  const inv = [path, `${path}/candidates`, "/employer/requirements", "/employer/dashboard", "/employer/interviews"];
  const share = useAction((agency_org_id: string | null) => api.post(`${path}/share`, { agency_org_id }), {
    invalidate: inv, success: (r: any) => (r.shared_with_org_id ? "Shared — the agency has been notified." : "Sharing stopped."), onSuccess: () => setShareOpen(false),
  });
  const schedule = useAction(() => api.post("/employer/interviews", {
    shortlist_id: iv!.c.shortlist_id, title: iv!.f.title, scheduled_at: new Date(iv!.f.scheduled_at).toISOString(),
    duration_minutes: Number(iv!.f.duration_minutes) || 60, mode: iv!.f.mode, location: iv!.f.location || null, round_name: iv!.f.round_name || null,
  }), { invalidate: inv, success: "Interview scheduled — the candidate and agency were notified.", onSuccess: () => setIv(null) });

  return (
    <Query q={q}>
      {(r) => (
        <>
          <Link href="/employer/requirements" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Requirements</Link>
          <PageHeader title={r.title}
            description={r.shared_with ? <>Shared with <strong className="text-ink-2">{r.shared_with.name}</strong></> : "Not shared with an agency yet"}
            actions={<>
              <StatusBadge status={r.status} />
              <Link href={`${path}/edit`}><Button icon={<Pencil className="size-4" />}>Edit</Button></Link>
              <Button variant="primary" icon={<Share2 className="size-4" />} onClick={() => { setAgId(r.shared_with?.id ?? ""); setShareOpen(true); }}>{r.shared_with ? "Change agency" : "Share with agency"}</Button>
            </>}
          />
          <div className="grid gap-6 xl:grid-cols-[1fr_22rem]">
            <div className="min-w-0 space-y-4">
              <Query q={cands} empty={(d) => !d.length && <Panel><EmptyState title="No candidates yet">{r.shared_with ? "The agency shares candidates here once they meet every mandatory requirement and consent to sharing." : "Share this requirement with a partner agency to receive candidates."}</EmptyState></Panel>}>
                {(d) => <>{d.map((c) => <Candidate key={c.shortlist_id} c={c} inv={inv} onSchedule={() => setIv({ c, f: { ...EMPTY_IV, title: `${r.title} interview` } })} />)}</>}
              </Query>
            </div>
            <Panel title="Criteria">
              <KV rows={[
                ["Required", <SkillList key="r" skills={r.required_skills} max={30} />],
                ["Preferred", <SkillList key="p" skills={r.preferred_skills} max={30} />],
                ["Degree", r.min_degree ? `${humanize(r.min_degree)}${r.fields_of_study?.length ? ` in ${r.fields_of_study.join(", ")}` : ""}` : "Any"],
                ["Experience", r.min_experience_years != null ? `${r.min_experience_years}${r.max_experience_years != null ? `–${r.max_experience_years}` : "+"} yrs` : "Any"],
                ["Location", [r.locations?.join(", "), r.work_mode && humanize(r.work_mode)].filter(Boolean).join(" · ") || "—"],
                ["Openings", r.openings], ["Salary", r.salary_text || "—"],
              ]} />
            </Panel>
          </div>

          <Modal open={shareOpen} onClose={() => setShareOpen(false)} title="Share with a partner agency" footer={<>
            {r.shared_with && <Button variant="ghost" loading={share.isPending && share.variables === null} onClick={() => share.mutate(null)}>Stop sharing</Button>}
            <Button onClick={() => setShareOpen(false)}>Cancel</Button>
            <Button variant="primary" disabled={!agId} loading={share.isPending && share.variables !== null} onClick={() => share.mutate(agId)}>Share</Button>
          </>}>
            <div className="grid gap-3">
              <p className="text-sm text-ink-3">The agency sees this requirement and matches its students. You only see students who meet every mandatory criterion and consent.</p>
              <Field label="Search agencies"><Input value={agQ} onChange={(e) => setAgQ(e.target.value)} /></Field>
              <div className="max-h-64 overflow-auto rounded-md border border-line">
                {(agencies.data ?? []).map((a) => (
                  <label key={a.id} className={`flex cursor-pointer items-center gap-2 border-b border-line px-3 py-2 text-sm last:border-0 ${agId === a.id ? "bg-accent-soft" : "hover:bg-surface-2"}`}>
                    <input type="radio" name="agency" checked={agId === a.id} onChange={() => setAgId(a.id)} />
                    <span className="text-ink">{a.name}</span>{a.website && <span className="text-xs text-ink-3">{a.website}</span>}
                    {r.shared_with?.id === a.id && <Badge tone="accent" className="ml-auto">Current</Badge>}
                  </label>
                ))}
                {agencies.data && !agencies.data.length && <p className="px-3 py-4 text-sm text-ink-3">No agencies found.</p>}
              </div>
            </div>
          </Modal>
          <Modal open={!!iv} onClose={() => setIv(null)} title={`Schedule interview — ${iv?.c.profile.full_name ?? ""}`} footer={<><Button onClick={() => setIv(null)}>Cancel</Button><Button variant="primary" disabled={!iv?.f.title || !iv?.f.scheduled_at} loading={schedule.isPending} onClick={() => schedule.mutate()}>Schedule</Button></>}>
            {iv && (
              <div className="grid gap-3">
                <Field label="Title"><Input value={iv.f.title} onChange={(e) => setIv({ ...iv, f: { ...iv.f, title: e.target.value } })} /></Field>
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Date & time"><Input type="datetime-local" value={iv.f.scheduled_at} onChange={(e) => setIv({ ...iv, f: { ...iv.f, scheduled_at: e.target.value } })} /></Field>
                  <Field label="Duration (min)"><Input type="number" min={15} step={15} value={iv.f.duration_minutes} onChange={(e) => setIv({ ...iv, f: { ...iv.f, duration_minutes: e.target.value } })} /></Field>
                  <Field label="Mode"><Select value={iv.f.mode} onChange={(e) => setIv({ ...iv, f: { ...iv.f, mode: e.target.value } })} options={["online", "onsite", "phone"]} /></Field>
                  <Field label="Round"><Input value={iv.f.round_name} onChange={(e) => setIv({ ...iv, f: { ...iv.f, round_name: e.target.value } })} /></Field>
                </div>
                <Field label="Location or meeting link"><Input value={iv.f.location} onChange={(e) => setIv({ ...iv, f: { ...iv.f, location: e.target.value } })} /></Field>
              </div>
            )}
          </Modal>
        </>
      )}
    </Query>
  );
}
