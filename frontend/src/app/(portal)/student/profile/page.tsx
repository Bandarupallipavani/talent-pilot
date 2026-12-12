"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AcademicsPanel } from "@/components/eligibility";
import { Badge, Button, EmptyState, Field, Input, Notice, PageHeader, Panel, Query, Select, TagInput, Textarea, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize, years } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const WORK_MODES = ["remote", "hybrid", "onsite"];
const EMP_TYPES = ["full_time", "internship", "part_time", "contract"];
const INV = ["/student/me", "/student/dashboard", "/student/matches"];

function Checks({ options, value, onChange }: { options: string[]; value: string[]; onChange: (v: string[]) => void }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {options.map((o) => {
        const on = value.includes(o);
        return (
          <button key={o} type="button" aria-pressed={on} onClick={() => onChange(on ? value.filter((x) => x !== o) : [...value, o])}
            className={`rounded-md border px-2.5 py-1 text-[13px] ${on ? "border-accent bg-accent-soft text-accent-ink" : "border-line-strong text-ink-2 hover:bg-surface-2"}`}>
            {humanize(o)}
          </button>
        );
      })}
    </div>
  );
}

export default function ProfilePage() {
  const q = useApi<any>("/student/me");
  const [p, setP] = useState({ headline: "", summary: "", preferred_titles: [] as string[], career_interests: [] as string[] });
  const [c, setC] = useState({ phone: "", location: "", linkedin_url: "", github_url: "", portfolio_url: "" });
  const [pref, setPref] = useState<any>({ titles: [], locations: [], work_modes: [], employment_types: [], posted_within_days: 30, keywords: [], min_salary: "", currency: "INR" });
  const [auto, setAuto] = useState(false);
  const [newSkills, setNewSkills] = useState<string[]>([]);

  useEffect(() => {
    const d = q.data;
    if (!d) return;
    const pr = d.profile || {}, st = d.student;
    setP({ headline: pr.headline ?? "", summary: pr.summary ?? "", preferred_titles: pr.preferred_titles ?? [], career_interests: pr.career_interests ?? [] });
    setC({ phone: st.phone ?? pr.phone ?? "", location: st.location ?? pr.location ?? "", linkedin_url: st.linkedin_url ?? pr.links?.linkedin ?? "", github_url: st.github_url ?? pr.links?.github ?? "", portfolio_url: st.portfolio_url ?? "" });
    setPref({ titles: [], locations: [], work_modes: [], employment_types: [], keywords: [], posted_within_days: 30, currency: "INR", min_salary: "", ...st.preferences });
    setAuto(!!st.auto_prepare_applications);
  }, [q.data]);

  const saveProfile = useAction(() => api.patch("/student/profile", p), { invalidate: INV, success: "Profile saved." });
  const addSkills = useAction(() => api.patch("/student/profile", { add_skills: newSkills }), { invalidate: INV, success: "Skills added as self-reported.", onSuccess: () => setNewSkills([]) });
  const removeSkill = useAction((s: string) => api.patch("/student/profile", { remove_skills: [s] }), { invalidate: INV, success: "Skill removed." });
  const saveMe = useAction(() => {
    const blank = (v: string) => v.trim() || null;
    return api.patch("/student/me", {
      phone: blank(c.phone), location: blank(c.location), linkedin_url: blank(c.linkedin_url), github_url: blank(c.github_url), portfolio_url: blank(c.portfolio_url),
      auto_prepare_applications: auto,
      preferences: { ...pref, min_salary: pref.min_salary === "" || pref.min_salary == null ? null : Number(pref.min_salary), posted_within_days: Number(pref.posted_within_days) },
    });
  }, { invalidate: INV, success: "Saved. Your matches are being recalculated." });

  return (
    <Query q={q}>
      {(d) => {
        const pr = d.profile || {};
        const hasProfile = !!pr.full_name || (pr.skills?.length ?? 0) > 0;
        return (
          <>
            <PageHeader
              title={pr.full_name || "Your profile"}
              description={hasProfile ? <>Built from your resume{pr.extraction_method ? ` (${pr.extraction_method === "hybrid" ? "rules + AI" : "rule-based"} extraction)` : ""}. Completeness <span className="num font-medium text-ink">{pr.completeness ?? 0}%</span>{d.agency ? <> · Managed with <strong className="text-ink-2">{d.agency.name}</strong></> : null}</> : "Upload a resume to build your profile."}
            />
            {!hasProfile ? (
              <EmptyState title="No profile yet" action={<Link href="/student/resumes"><Button variant="primary">Upload a resume</Button></Link>}>Your profile is extracted from your resume; nothing is invented.</EmptyState>
            ) : (
              <div className="grid gap-6 xl:grid-cols-[1fr_24rem]">
                <div className="min-w-0 space-y-6">
                  {pr.missing_sections?.length > 0 && (
                    <Notice tone="warn" title="Missing from your resume">
                      <ul className="list-disc pl-4">{pr.missing_sections.map((m: any, i: number) => <li key={i}>{typeof m === "string" ? m : m.message}</li>)}</ul>
                    </Notice>
                  )}
                  <Panel title="Summary" actions={<Button size="sm" variant="primary" loading={saveProfile.isPending} onClick={() => saveProfile.mutate()}>Save</Button>}>
                    <div className="grid gap-4">
                      <Field label="Headline"><Input value={p.headline} maxLength={300} onChange={(e) => setP({ ...p, headline: e.target.value })} /></Field>
                      <Field label="Summary"><Textarea className="min-h-28" maxLength={3000} value={p.summary} onChange={(e) => setP({ ...p, summary: e.target.value })} /></Field>
                      <div className="grid gap-4 md:grid-cols-2">
                        <Field group label="Roles you want" hint="Used for matching and career guidance"><TagInput value={p.preferred_titles} max={10} onChange={(v) => setP({ ...p, preferred_titles: v })} placeholder="Backend Engineer, Data Analyst" aria-label="Roles you want" /></Field>
                        <Field group label="Career interests"><TagInput value={p.career_interests} max={10} onChange={(v) => setP({ ...p, career_interests: v })} placeholder="Fintech, ML infrastructure" aria-label="Career interests" /></Field>
                      </div>
                    </div>
                  </Panel>

                  <Panel title="Skills" description="Skills from your resume carry their evidence. Skills you add are marked self-reported and are never inserted into tailored resumes without evidence.">
                    <div className="flex flex-wrap gap-1.5">
                      {pr.skills.map((s: any) => (
                        <span key={s.skill} className="group inline-flex items-center gap-1 rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink" title={s.evidence?.length ? `Evidence: ${s.evidence.join(", ")}` : undefined}>
                          {s.skill}
                          {s.source === "user" && <span className="text-[10px] text-warn">self</span>}
                          <button type="button" className="text-ink-3 hover:text-bad" aria-label={`Remove ${s.skill}`} onClick={() => removeSkill.mutate(s.skill)}>×</button>
                        </span>
                      ))}
                    </div>
                    <div className="mt-4 flex items-end gap-2">
                      <Field group label="Add skills you genuinely have" className="flex-1"><TagInput value={newSkills} onChange={setNewSkills} max={30} placeholder="Type and press Enter" aria-label="New skills" /></Field>
                      <Button disabled={!newSkills.length} loading={addSkills.isPending} onClick={() => addSkills.mutate()}>Add</Button>
                    </div>
                  </Panel>

                  <Panel title="From your resume" description="Read-only — upload an updated resume to change these">
                    <div className="space-y-5 text-sm">
                      <section>
                        <h3 className="mb-2 text-xs font-medium tracking-wide text-ink-3 uppercase">Experience · {years(pr.total_experience_months)}</h3>
                        {pr.experience?.length ? pr.experience.map((e: any, i: number) => (
                          <div key={i} className="mb-3">
                            <div className="font-medium text-ink">{e.title}{e.company ? ` · ${e.company}` : ""} {e.kind !== "job" && e.kind && <Badge>{humanize(e.kind)}</Badge>}</div>
                            <div className="num text-xs text-ink-3">{e.start ?? "?"} – {e.is_current ? "present" : e.end ?? "?"}{e.months ? ` · ${e.months} mo` : ""}</div>
                            {e.bullets?.length > 0 && <ul className="mt-1 list-disc pl-4 text-ink-2">{e.bullets.slice(0, 4).map((b: string, j: number) => <li key={j}>{b}</li>)}</ul>}
                          </div>
                        )) : <p className="text-ink-3">None found.</p>}
                      </section>
                      <section>
                        <h3 className="mb-2 text-xs font-medium tracking-wide text-ink-3 uppercase">Education</h3>
                        {pr.education?.length ? pr.education.map((e: any, i: number) => (
                          <div key={i} className="mb-2"><div className="font-medium text-ink">{e.degree || humanize(e.degree_level ?? "")}{e.field ? ` — ${e.field}` : ""}</div><div className="text-xs text-ink-3">{e.institution}{e.end_year ? ` · ${e.end_year}` : ""}{e.grade ? ` · ${e.grade}` : ""}</div></div>
                        )) : <p className="text-ink-3">None found.</p>}
                      </section>
                      <section>
                        <h3 className="mb-2 text-xs font-medium tracking-wide text-ink-3 uppercase">Projects</h3>
                        {pr.projects?.length ? pr.projects.map((x: any, i: number) => (
                          <div key={i} className="mb-2"><div className="font-medium text-ink">{x.name}</div>{x.description && <div className="text-ink-2">{x.description}</div>}{x.technologies?.length > 0 && <div className="text-xs text-ink-3">{x.technologies.join(" · ")}</div>}</div>
                        )) : <p className="text-ink-3">None found.</p>}
                      </section>
                      {pr.certifications?.length > 0 && (
                        <section>
                          <h3 className="mb-2 text-xs font-medium tracking-wide text-ink-3 uppercase">Certifications</h3>
                          <ul className="space-y-1">{pr.certifications.map((x: any, i: number) => <li key={i} className="text-ink">{x.name}<span className="text-xs text-ink-3">{x.issuer ? ` · ${x.issuer}` : ""}{x.year ? ` · ${x.year}` : ""}</span></li>)}</ul>
                        </section>
                      )}
                    </div>
                  </Panel>
                </div>

                <div className="space-y-6">
                  <AcademicsPanel />
                  <Panel title="Job preferences" description="Discovery and matching use these" actions={<Button size="sm" variant="primary" loading={saveMe.isPending} onClick={() => saveMe.mutate()}>Save</Button>}>
                    <div className="grid gap-4">
                      <Field group label="Job titles"><TagInput value={pref.titles ?? []} onChange={(v) => setPref({ ...pref, titles: v })} placeholder="Software Engineer" aria-label="Job titles" /></Field>
                      <Field group label="Locations"><TagInput value={pref.locations ?? []} onChange={(v) => setPref({ ...pref, locations: v })} placeholder="Bengaluru, Remote" aria-label="Locations" /></Field>
                      <Field group label="Work mode"><Checks options={WORK_MODES} value={pref.work_modes ?? []} onChange={(v) => setPref({ ...pref, work_modes: v })} /></Field>
                      <Field group label="Employment type"><Checks options={EMP_TYPES} value={pref.employment_types ?? []} onChange={(v) => setPref({ ...pref, employment_types: v })} /></Field>
                      <Field group label="Keywords"><TagInput value={pref.keywords ?? []} onChange={(v) => setPref({ ...pref, keywords: v })} placeholder="fintech, open source" aria-label="Keywords" /></Field>
                      <div className="grid grid-cols-[1fr_6rem] gap-2">
                        <Field label="Minimum salary (yearly)"><Input type="number" min={0} value={pref.min_salary ?? ""} onChange={(e) => setPref({ ...pref, min_salary: e.target.value })} /></Field>
                        <Field label="Currency"><Select value={pref.currency ?? "INR"} onChange={(e) => setPref({ ...pref, currency: e.target.value })} options={[{ value: "INR", label: "INR" }, { value: "USD", label: "USD" }, { value: "EUR", label: "EUR" }, { value: "GBP", label: "GBP" }]} /></Field>
                      </div>
                      <Field label="Only jobs posted within"><Select value={String(pref.posted_within_days ?? 30)} onChange={(e) => setPref({ ...pref, posted_within_days: Number(e.target.value) })} options={[7, 14, 30, 60, 90].map((n) => ({ value: String(n), label: `${n} days` }))} /></Field>
                      <Toggle checked={auto} onChange={setAuto} label="Prepare applications for strong matches automatically" hint="The agent drafts them; you still approve every one before anything is submitted." />
                    </div>
                  </Panel>
                  <Panel title="Contact & links" actions={<Button size="sm" loading={saveMe.isPending} onClick={() => saveMe.mutate()}>Save</Button>}>
                    <div className="grid gap-3">
                      <Field label="Phone"><Input value={c.phone} onChange={(e) => setC({ ...c, phone: e.target.value })} /></Field>
                      <Field label="Location"><Input value={c.location} onChange={(e) => setC({ ...c, location: e.target.value })} /></Field>
                      <Field label="LinkedIn URL"><Input type="url" value={c.linkedin_url} onChange={(e) => setC({ ...c, linkedin_url: e.target.value })} /></Field>
                      <Field label="GitHub URL"><Input type="url" value={c.github_url} onChange={(e) => setC({ ...c, github_url: e.target.value })} /></Field>
                      <Field label="Portfolio URL"><Input type="url" value={c.portfolio_url} onChange={(e) => setC({ ...c, portfolio_url: e.target.value })} /></Field>
                    </div>
                  </Panel>
                </div>
              </div>
            )}
          </>
        );
      }}
    </Query>
  );
}
