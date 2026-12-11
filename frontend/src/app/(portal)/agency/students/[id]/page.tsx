"use client";

import { ArrowLeft, Upload } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Badge, FileButton, KV, Notice, PageHeader, Panel, Query, Select, SkillList, StatusBadge, Table, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize, timeAgo, years } from "@/lib/format";
import { useAction, useApi, useWorkflow } from "@/lib/hooks";

const ACCEPT = ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export default function AgencyStudentDetail() {
  const { id } = useParams<{ id: string }>();
  const path = `/agency/students/${id}`;
  const q = useApi<any>(path);
  const [runId, setRunId] = useState<string | null>(null);
  const wf = useWorkflow(runId);
  const busy = !!runId && (!wf.data || ["queued", "running"].includes(wf.data.status));
  const upload = useAction((f: File) => api.upload(`${path}/resume`, f), { invalidate: [path], success: "Resume uploaded — parsing now.", onSuccess: (r: any) => setRunId(r.workflow_run_id) });
  const patch = useAction((placement_status: string) => api.patch(path, { placement_status }), { invalidate: [path, "/agency/students", "/agency/dashboard"], success: "Status updated." });
  const wfStatus = wf.data?.status;
  useEffect(() => {
    if (wfStatus === "completed") { setRunId(null); q.refetch(); }
  }, [wfStatus]); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <Query q={q}>
      {(d) => {
        const s = d.student, p = d.profile || {};
        const mgmt = d.consents.find((c: any) => c.scope === "agency_management");
        return (
          <>
            <Link href="/agency/students" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Students</Link>
            <PageHeader
              title={s.full_name}
              description={<>{s.email}{s.location ? ` · ${s.location}` : ""}{s.phone ? ` · ${s.phone}` : ""}</>}
              actions={<>
                <Select aria-label="Placement status" className="w-36" value={s.placement_status} onChange={(e) => patch.mutate(e.target.value)} options={["searching", "placed", "paused"]} />
                <FileButton accept={ACCEPT} loading={upload.isPending || busy} onFile={(f) => upload.mutate(f)}><Upload className="size-4" /> Upload resume</FileButton>
              </>}
            />
            <div className="mb-6 space-y-2">
              {s.invited && <Notice tone="warn" title="The student hasn't accepted the invitation yet">They can&apos;t see or approve anything until they set a password.</Notice>}
              {mgmt && mgmt.status !== "granted" && <Notice tone={mgmt.status === "pending" ? "info" : "bad"} title={`Agency access: ${humanize(mgmt.status)}`}>{mgmt.status === "pending" ? "Waiting for the student to confirm your agency in their privacy settings." : "The student has not granted your agency access."}</Notice>}
              {wf.data?.status === "failed" && <Notice tone="bad" title="Resume processing failed">{wf.data.error}</Notice>}
            </div>
            <div className="grid gap-6 xl:grid-cols-[1fr_24rem]">
              <div className="min-w-0 space-y-6">
                <Panel title="Profile" description={p.extraction_method ? `Extracted from the resume · ${p.completeness ?? 0}% complete` : "No resume parsed yet"}>
                  {p.full_name ? (
                    <div className="space-y-4 text-sm">
                      {p.headline && <p className="font-medium text-ink">{p.headline}</p>}
                      {p.summary && <p className="text-ink-2">{p.summary}</p>}
                      <KV rows={[["Degree", p.highest_degree ? humanize(p.highest_degree) : "—"], ["Experience", years(p.total_experience_months)], ["Preferred roles", p.preferred_titles?.join(", ") || "—"]]} />
                      <div><div className="mb-1 text-xs text-ink-3">Skills</div><SkillList skills={p.skills.map((x: any) => x.skill)} max={40} /></div>
                      {p.education?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Education</div>{p.education.map((e: any, i: number) => <div key={i} className="text-ink">{e.degree || humanize(e.degree_level ?? "")}{e.field ? ` — ${e.field}` : ""} <span className="text-ink-3">· {e.institution}{e.end_year ? ` · ${e.end_year}` : ""}{e.grade ? ` · ${e.grade}` : ""}</span></div>)}</div>}
                      {p.experience?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Experience</div>{p.experience.map((e: any, i: number) => <div key={i} className="text-ink">{e.title}{e.company ? ` · ${e.company}` : ""} <span className="num text-ink-3">{e.months ? `${e.months} mo` : ""}</span></div>)}</div>}
                      {p.projects?.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Projects</div>{p.projects.map((x: any, i: number) => <div key={i} className="text-ink">{x.name} <span className="text-xs text-ink-3">{x.technologies?.join(" · ")}</span></div>)}</div>}
                    </div>
                  ) : <p className="text-sm text-ink-3">Upload the student&apos;s resume, or ask them to upload it from their portal.</p>}
                </Panel>
                <Panel title="Shortlisted for" flush>
                  {d.shortlists.length ? (
                    <Table>
                      <thead><tr><Th>Requirement</Th><Th className="text-right">Score</Th><Th>Eligible</Th><Th>Stage</Th></tr></thead>
                      <tbody>{d.shortlists.map((x: any) => (
                        <tr key={x.id}>
                          <Td><Link className="text-ink hover:text-accent hover:underline" href={`/agency/requirements/${x.requirement_id}`}>{x.requirement_title}</Link></Td>
                          <Td className="num text-right">{Math.round(x.score)}</Td>
                          <Td>{x.eligible ? <Badge tone="ok">Eligible</Badge> : <Badge tone="bad" className="whitespace-normal">{x.mandatory_gaps?.[0] ?? "Not eligible"}</Badge>}</Td>
                          <Td><StatusBadge status={x.status} /></Td>
                        </tr>
                      ))}</tbody>
                    </Table>
                  ) : <p className="px-4 py-4 text-sm text-ink-3">Not matched to any requirement yet.</p>}
                </Panel>
                <Panel title="Applications the student is tracking" flush>
                  {d.applications.length ? (
                    <Table>
                      <thead><tr><Th>Role</Th><Th>Stage</Th><Th>Approval</Th><Th>Updated</Th></tr></thead>
                      <tbody>{d.applications.map((a: any) => <tr key={a.id}><Td><div className="text-ink">{a.job_title}</div><div className="text-xs text-ink-3">{a.company_name}</div></Td><Td><StatusBadge status={a.status} /></Td><Td><StatusBadge status={a.approval_status} /></Td><Td className="text-ink-3">{timeAgo(a.updated_at)}</Td></tr>)}</tbody>
                    </Table>
                  ) : <p className="px-4 py-4 text-sm text-ink-3">None.</p>}
                </Panel>
              </div>
              <div className="space-y-6">
                <Panel title="Consents" description="What this student has allowed your agency to do">
                  {d.consents.length ? (
                    <ul className="space-y-2 text-sm">{d.consents.map((c: any) => (
                      <li key={c.id} className="flex items-start justify-between gap-2">
                        <span className="text-ink-2">{c.scope === "agency_management" ? "Manage placement" : "Share with employer"}<span className="block text-xs text-ink-3">{fmtDate(c.created_at)}{c.expires_at ? ` · expires ${fmtDate(c.expires_at)}` : ""}</span></span>
                        <StatusBadge status={c.status} />
                      </li>
                    ))}</ul>
                  ) : <p className="text-sm text-ink-3">None.</p>}
                </Panel>
                <Panel title="Resumes">
                  {d.resumes.length ? <ul className="space-y-2 text-sm">{d.resumes.map((r: any) => <li key={r.id} className="flex items-center justify-between gap-2"><span className="min-w-0 truncate text-ink">{r.filename}{r.is_primary && <Badge tone="accent" className="ml-1">Primary</Badge>}<span className="block text-xs text-ink-3">{r.label ?? "Uploaded by student"} · {timeAgo(r.created_at)}</span></span><StatusBadge status={r.status} /></li>)}</ul> : <p className="text-sm text-ink-3">None.</p>}
                </Panel>
                <Panel title="Interviews">
                  {d.interviews.length ? <ul className="space-y-2 text-sm">{d.interviews.map((x: any) => <li key={x.id}><div className="text-ink">{x.title}</div><div className="text-xs text-ink-3">{fmtDate(x.scheduled_at, true)} · {humanize(x.status)}</div></li>)}</ul> : <p className="text-sm text-ink-3">None.</p>}
                </Panel>
              </div>
            </div>
          </>
        );
      }}
    </Query>
  );
}
