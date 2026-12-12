"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { PracticeArea } from "@/components/forge";
import { Button, EmptyState, Field, Modal, PageHeader, Panel, Query, Select, StatusBadge, Table, Tabs, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

type Tab = "practice" | "sessions";

function PrepInner() {
  const sp = useSearchParams();
  const router = useRouter();
  const tab: Tab = sp.get("tab") === "sessions" ? "sessions" : "practice";
  return (
    <>
      <PageHeader
        title="Prepare for interviews"
        description="Mock interviews, a study plan and coding practice in the practice area, plus quick question sets built from your profile and a job's requirements. Feedback is practice, not a prediction."
      />
      <Tabs<Tab> value={tab} onChange={(t) => router.replace(`/student/interview-prep?tab=${t}`, { scroll: false })}
        tabs={[{ id: "practice", label: "Practice area (InterviewForge)" }, { id: "sessions", label: "Quick question sets" }]} />
      {tab === "practice" ? <PracticeArea initialJob={sp.get("job")} /> : <PrepList />}
    </>
  );
}

export default function PrepPage() {
  return <Suspense><PrepInner /></Suspense>;
}

function PrepList() {
  const router = useRouter();
  const q = useApi<any[]>("/student/interview-prep");
  const apps = useApi<any[]>("/student/applications");
  const [open, setOpen] = useState(false);
  const [jobId, setJobId] = useState("");
  const create = useAction(() => api.post("/student/interview-prep", { job_id: jobId || null }), {
    invalidate: ["/student/interview-prep"], success: "Practice session ready.", onSuccess: (s: any) => router.push(`/student/interview-prep/${s.id}`),
  });
  const jobs = Array.from(new Map((apps.data ?? []).map((a) => [a.job_id, `${a.job.title} · ${a.job.company_name}`])).entries());

  return (
    <>
      <div className="mb-3 flex items-center justify-between gap-3">
        <p className="text-sm text-ink-3">Questions built from your profile and the job&apos;s requirements. Answers get feedback on structure, depth and clarity.</p>
        <Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setOpen(true)}>New session</Button>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No practice sessions" action={<Button variant="primary" onClick={() => setOpen(true)}>Start one</Button>}>Pick a job you applied to, or practice general questions.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>Session</Th><Th className="text-right">Questions</Th><Th className="text-right">Readiness</Th><Th>Status</Th><Th>Created</Th></tr></thead>
              <tbody>
                {d.map((s) => (
                  <tr key={s.id} className="hover:bg-surface-2/50">
                    <Td><Link className="font-medium text-ink hover:text-accent hover:underline" href={`/student/interview-prep/${s.id}`}>{s.title}</Link></Td>
                    <Td className="num text-right">{s.questions?.length ?? 0}</Td>
                    <Td className="num text-right">{s.readiness_score != null ? Math.round(s.readiness_score) : "—"}</Td>
                    <Td><StatusBadge status={s.status} /></Td>
                    <Td className="whitespace-nowrap text-ink-3">{fmtDate(s.created_at)}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={open} onClose={() => setOpen(false)} title="New practice session" footer={<><Button onClick={() => setOpen(false)}>Cancel</Button><Button variant="primary" loading={create.isPending} onClick={() => create.mutate()}>Create</Button></>}>
        <Field label="Practice for" hint="Job-specific sessions focus on that role's required skills.">
          <Select value={jobId} onChange={(e) => setJobId(e.target.value)} options={[{ value: "", label: "General (based on my profile)" }, ...jobs.map(([value, label]) => ({ value, label }))]} />
        </Field>
      </Modal>
    </>
  );
}
