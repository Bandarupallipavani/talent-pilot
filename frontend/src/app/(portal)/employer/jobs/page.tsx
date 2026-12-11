"use client";

import { Plus } from "lucide-react";
import { useState } from "react";
import { Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, SkillList, StatusBadge, Table, Td, Textarea, Th, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY = { title: "", description: "", location: "", work_mode: "onsite", employment_type: "", salary_min: "", salary_max: "", salary_currency: "INR", apply_url: "", department: "", is_active: true };
type J = typeof EMPTY & { id?: string };

export default function EmployerJobs() {
  const q = useApi<any[]>("/employer/jobs");
  const [form, setForm] = useState<J | null>(null);
  const save = useAction(() => {
    const f = form!;
    const n = (v: string) => (v.trim() ? Number(v) : null);
    const body = { title: f.title, description: f.description, location: f.location || null, work_mode: f.work_mode, employment_type: f.employment_type || null,
      salary_min: n(f.salary_min), salary_max: n(f.salary_max), salary_currency: f.salary_currency, apply_url: f.apply_url || null, department: f.department || null, is_active: f.is_active };
    return f.id ? api.patch(`/employer/jobs/${f.id}`, body) : api.post("/employer/jobs", body);
  }, { invalidate: ["/employer/jobs", "/employer/dashboard"], success: "Saved — the JD agent extracted the requirements.", onSuccess: () => setForm(null) });
  const ev = (k: keyof J) => (e: { target: { value: string } }) => setForm({ ...form!, [k]: e.target.value });
  const edit = (j: any) => setForm({ id: j.id, title: j.title, description: j.description_text ?? "", location: j.location ?? "", work_mode: j.work_mode ?? "onsite", employment_type: j.employment_type ?? "",
    salary_min: j.salary_min != null ? String(j.salary_min) : "", salary_max: j.salary_max != null ? String(j.salary_max) : "", salary_currency: j.salary_currency ?? "INR", apply_url: j.apply_url ?? "", department: j.department ?? "", is_active: j.is_active });

  return (
    <>
      <PageHeader title="Job posts" description="Posts appear in TalentPilot's job search and are matched to students automatically. Applications go to your apply link." actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Post a job</Button>} />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No job posts" action={<Button variant="primary" onClick={() => setForm({ ...EMPTY })}>Post a job</Button>} />}>
          {(d) => (
            <Table>
              <thead><tr><Th>Role</Th><Th>Extracted skills</Th><Th>Level</Th><Th>Posted</Th><Th>Status</Th><Th /></tr></thead>
              <tbody>
                {d.map((j) => (
                  <tr key={j.id}>
                    <Td><div className="font-medium text-ink">{j.title}</div><div className="text-xs text-ink-3">{[j.location, humanize(j.work_mode ?? ""), j.employment_type && humanize(j.employment_type)].filter(Boolean).join(" · ")}</div></Td>
                    <Td className="max-w-72"><SkillList skills={j.required_skills} max={6} /></Td>
                    <Td>{j.experience_level ? humanize(j.experience_level) : "—"}</Td>
                    <Td className="text-ink-3">{fmtDate(j.posted_at)}</Td>
                    <Td><StatusBadge status={j.is_active ? "active" : "closed"} /></Td>
                    <Td className="text-right"><Button size="sm" variant="ghost" onClick={() => edit(j)}>Edit</Button></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={!!form} onClose={() => setForm(null)} wide title={form?.id ? "Edit job post" : "Post a job"} footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={(form?.title.length ?? 0) < 2 || (form?.description.length ?? 0) < 30} loading={save.isPending} onClick={() => save.mutate()}>{form?.id ? "Save" : "Publish"}</Button></>}>
        {form && (
          <div className="grid gap-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Title"><Input value={form.title} onChange={ev("title")} /></Field>
              <Field label="Department"><Input value={form.department} onChange={ev("department")} /></Field>
            </div>
            <Field label="Description" hint="Include required skills, education and experience — the JD agent extracts them for matching. At least 30 characters."><Textarea className="min-h-56" value={form.description} onChange={ev("description")} /></Field>
            <div className="grid gap-3 sm:grid-cols-3">
              <Field label="Location"><Input value={form.location} onChange={ev("location")} /></Field>
              <Field label="Work mode"><Select value={form.work_mode} onChange={ev("work_mode")} options={["onsite", "hybrid", "remote"]} /></Field>
              <Field label="Type"><Select value={form.employment_type} onChange={ev("employment_type")} options={[{ value: "", label: "Infer from text" }, "full_time", "internship", "part_time", "contract"]} /></Field>
              <Field label="Salary min (yearly)"><Input type="number" min={0} value={form.salary_min} onChange={ev("salary_min")} /></Field>
              <Field label="Salary max (yearly)"><Input type="number" min={0} value={form.salary_max} onChange={ev("salary_max")} /></Field>
              <Field label="Currency"><Select value={form.salary_currency} onChange={ev("salary_currency")} options={[{ value: "INR", label: "INR" }, { value: "USD", label: "USD" }, { value: "EUR", label: "EUR" }, { value: "GBP", label: "GBP" }]} /></Field>
            </div>
            <Field label="Apply URL" hint="Where candidates apply. TalentPilot never submits applications automatically."><Input type="url" value={form.apply_url} onChange={ev("apply_url")} /></Field>
            <Toggle label="Accepting applications" checked={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} />
          </div>
        )}
      </Modal>
    </>
  );
}
