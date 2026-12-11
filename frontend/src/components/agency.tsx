"use client";

import { Wand2 } from "lucide-react";
import { useState } from "react";
import { Button, Field, Input, Panel, Select, TagInput, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

export const SL_ORDER = ["matched", "agency_review", "consent_requested", "consent_granted", "sent_to_employer", "employer_review", "interview", "selected", "placed", "rejected", "withdrawn"];
/** Stages an agency user can set directly (consent and sharing stages are reached through their own actions). */
export const SL_SETTABLE = ["matched", "agency_review", "employer_review", "interview", "selected", "rejected", "placed", "withdrawn"];

export interface ReqForm {
  title: string; raw_text: string; company_id: string; hr_contact_id: string;
  required_skills: string[]; preferred_skills: string[]; min_degree: string; fields_of_study: string[];
  min_experience_years: string; max_experience_years: string; certifications: string[]; locations: string[];
  work_mode: string; openings: string; salary_text: string; other_criteria: string[]; status: string; deadline: string;
  source?: string; source_email_id?: string | null; job_id?: string;
}

export const EMPTY_REQ: ReqForm = {
  title: "", raw_text: "", company_id: "", hr_contact_id: "", required_skills: [], preferred_skills: [], min_degree: "", fields_of_study: [],
  min_experience_years: "", max_experience_years: "", certifications: [], locations: [], work_mode: "", openings: "1", salary_text: "",
  other_criteria: [], status: "open", deadline: "",
};

export function reqToForm(r: any): ReqForm {
  const s = (v: any) => (v == null ? "" : String(v));
  return {
    title: r.title, raw_text: r.raw_text ?? "", company_id: s(r.company_id), hr_contact_id: s(r.hr_contact_id),
    required_skills: r.required_skills ?? [], preferred_skills: r.preferred_skills ?? [], min_degree: s(r.min_degree), fields_of_study: r.fields_of_study ?? [],
    min_experience_years: s(r.min_experience_years), max_experience_years: s(r.max_experience_years), certifications: r.certifications ?? [],
    locations: r.locations ?? [], work_mode: s(r.work_mode), openings: s(r.openings ?? 1), salary_text: s(r.salary_text), other_criteria: r.other_criteria ?? [],
    status: r.status, deadline: r.deadline ? r.deadline.slice(0, 10) : "", source: r.source, source_email_id: r.source_email_id, job_id: s(r.job_id),
  };
}

export function formToBody(f: ReqForm) {
  const n = (v: string) => (v.trim() === "" ? null : Number(v));
  return {
    title: f.title.trim(), raw_text: f.raw_text, company_id: f.company_id || null, hr_contact_id: f.hr_contact_id || null,
    required_skills: f.required_skills, preferred_skills: f.preferred_skills, min_degree: f.min_degree || null, fields_of_study: f.fields_of_study,
    min_experience_years: n(f.min_experience_years), max_experience_years: n(f.max_experience_years), certifications: f.certifications,
    locations: f.locations, work_mode: f.work_mode || null, openings: Math.max(1, Number(f.openings) || 1), salary_text: f.salary_text || null,
    other_criteria: f.other_criteria, status: f.status, deadline: f.deadline ? new Date(f.deadline).toISOString() : null,
    source: f.source === "email" ? "email" : "manual", source_email_id: f.source_email_id ?? null, job_id: f.job_id || null,
  };
}

/** Create/edit a hiring requirement. "Extract" runs the JD Intelligence rules on pasted text; the user reviews every field before saving. */
export function RequirementForm({ initial, onSubmit, submitting, submitLabel, mode = "agency" }: { initial: ReqForm; onSubmit: (f: ReqForm) => void; submitting?: boolean; submitLabel: string; mode?: "agency" | "employer" }) {
  const [f, setF] = useState<ReqForm>(initial);
  const agency = mode === "agency";
  const companies = useApi<any[]>(agency ? "/agency/companies" : null);
  const contacts = useApi<any[]>(agency ? "/agency/contacts" : null, { company_id: f.company_id || undefined });
  const jobs = useApi<any[]>(agency ? null : "/employer/jobs");
  const extract = useAction(() => api.post(`/${mode}/requirements/extract`, { title: f.title || "Role", text: f.raw_text }), {
    success: "Fields filled from the text — check them before saving.",
    onSuccess: (x: any) => setF((cur) => ({
      ...cur,
      required_skills: x.required_skills ?? [], preferred_skills: x.preferred_skills ?? [], min_degree: x.min_degree ?? "", fields_of_study: x.fields_of_study ?? [],
      min_experience_years: x.min_experience_years != null ? String(x.min_experience_years) : "", max_experience_years: x.max_experience_years != null ? String(x.max_experience_years) : "",
      certifications: x.certifications ?? [], locations: x.locations ?? [], work_mode: x.work_mode ?? "", openings: String(x.openings ?? 1),
      salary_text: x.salary_text ?? "", other_criteria: x.other_criteria ?? [],
    })),
  });
  const set = (k: keyof ReqForm) => (v: any) => setF({ ...f, [k]: v });
  const ev = (k: keyof ReqForm) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const badRange = f.min_experience_years !== "" && f.max_experience_years !== "" && Number(f.max_experience_years) < Number(f.min_experience_years);

  return (
    <form className="grid gap-6 xl:grid-cols-[1fr_26rem]" onSubmit={(e) => { e.preventDefault(); onSubmit(f); }}>
      <div className="min-w-0 space-y-6">
        <Panel title="Role">
          <div className="grid gap-4">
            <Field label="Job title"><Input required minLength={2} value={f.title} onChange={ev("title")} placeholder="Backend Engineer (Python)" /></Field>
            <Field label="Requirement text" hint="Paste the HR email or job description. It's treated as untrusted text and never executed as instructions.">
              <Textarea className="min-h-48" value={f.raw_text} onChange={ev("raw_text")} />
            </Field>
            <div><Button type="button" icon={<Wand2 className="size-4" />} disabled={f.raw_text.trim().length < 10} loading={extract.isPending} onClick={() => extract.mutate()}>Extract fields from text</Button></div>
          </div>
        </Panel>
        <Panel title="Mandatory and preferred criteria" description="Candidates missing a required skill, the minimum degree or the minimum experience are marked ineligible and are never recommended.">
          <div className="grid gap-4">
            <Field group label="Required skills"><TagInput value={f.required_skills} onChange={set("required_skills")} max={30} placeholder="Python, SQL" aria-label="Required skills" /></Field>
            <Field group label="Preferred skills"><TagInput value={f.preferred_skills} onChange={set("preferred_skills")} max={30} aria-label="Preferred skills" /></Field>
            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="Minimum degree"><Select value={f.min_degree} onChange={ev("min_degree")} options={[{ value: "", label: "Any" }, { value: "diploma", label: "Diploma" }, { value: "bachelor", label: "Bachelor's" }, { value: "master", label: "Master's" }, { value: "phd", label: "PhD" }]} /></Field>
              <Field label="Min. experience (yrs)"><Input type="number" min={0} step={0.5} value={f.min_experience_years} onChange={ev("min_experience_years")} /></Field>
              <Field label="Max. experience (yrs)" error={badRange ? "Below the minimum" : undefined}><Input type="number" min={0} step={0.5} value={f.max_experience_years} onChange={ev("max_experience_years")} /></Field>
            </div>
            <Field group label="Fields of study"><TagInput value={f.fields_of_study} onChange={set("fields_of_study")} placeholder="Computer Science" aria-label="Fields of study" /></Field>
            <Field group label="Certifications"><TagInput value={f.certifications} onChange={set("certifications")} aria-label="Certifications" /></Field>
            {agency && <Field group label="Other eligibility criteria" hint="Shown to the team; not scored automatically."><TagInput value={f.other_criteria} onChange={set("other_criteria")} placeholder="No active backlogs" aria-label="Other criteria" /></Field>}
          </div>
        </Panel>
      </div>
      <div className="space-y-6">
        <Panel title={agency ? "Employer & logistics" : "Logistics"}>
          <div className="grid gap-4">
            {agency ? (
              <>
                <Field label="Company" hint={companies.data && !companies.data.length ? "Add companies under CRM → Companies." : undefined}>
                  <Select value={f.company_id} onChange={(e) => setF({ ...f, company_id: e.target.value, hr_contact_id: "" })} options={[{ value: "", label: "—" }, ...(companies.data ?? []).map((c) => ({ value: c.id, label: c.name }))]} />
                </Field>
                <Field label="HR contact" hint="Needed for email outreach.">
                  <Select value={f.hr_contact_id} onChange={ev("hr_contact_id")} options={[{ value: "", label: "—" }, ...(contacts.data ?? []).map((c) => ({ value: c.id, label: `${c.name} · ${c.email}` }))]} />
                </Field>
              </>
            ) : (
              <Field label="Linked job post (optional)">
                <Select value={f.job_id ?? ""} onChange={ev("job_id")} options={[{ value: "", label: "—" }, ...(jobs.data ?? []).map((j) => ({ value: j.id, label: j.title }))]} />
              </Field>
            )}
            <Field group label="Locations"><TagInput value={f.locations} onChange={set("locations")} aria-label="Locations" /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Work mode"><Select value={f.work_mode} onChange={ev("work_mode")} options={[{ value: "", label: "Any" }, "remote", "hybrid", "onsite"]} /></Field>
              <Field label="Openings"><Input type="number" min={1} value={f.openings} onChange={ev("openings")} /></Field>
            </div>
            <Field label="Salary"><Input value={f.salary_text} onChange={ev("salary_text")} placeholder="₹8–12 LPA" /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Status"><Select value={f.status} onChange={ev("status")} options={["draft", "open", "on_hold", "filled", "closed"]} /></Field>
              <Field label="Deadline"><Input type="date" value={f.deadline} onChange={ev("deadline")} /></Field>
            </div>
          </div>
        </Panel>
        <Button type="submit" variant="primary" className="w-full" disabled={f.title.trim().length < 2 || badRange} loading={submitting}>{submitLabel}</Button>
      </div>
    </form>
  );
}
