"use client";

import { ArrowLeft, CalendarPlus, ExternalLink, FileCheck2, Gauge, GraduationCap, Handshake, Send } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AtsReport, ChangeLog, VersionDownloads } from "@/components/ats";
import { JobMeta, REC_LABEL } from "@/components/jobs";
import { AcademicsModal, EligibilityChecks, STATUS } from "@/components/eligibility";
import { ScamNotice } from "@/components/trust";
import { Button, KV, Notice, PageHeader, Panel, Query, ScoreMeter, SkillList, StatusBadge } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi, useWorkflow } from "@/lib/hooks";

export default function JobDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const q = useApi<any>(`/student/jobs/${id}`);
  const [runId, setRunId] = useState<string | null>(null);
  const [showDesc, setShowDesc] = useState(false);
  const [lastOpt, setLastOpt] = useState<any>(null);
  const wf = useWorkflow(runId);

  const analyze = useAction(() => api.post(`/student/jobs/${id}/ats`), { invalidate: [`/student/jobs/${id}`], success: "ATS estimate updated." });
  const optimize = useAction(() => api.post(`/student/jobs/${id}/optimize`), {
    invalidate: [`/student/jobs/${id}`, "/student/versions"],
    success: "Tailored resume created from your verified profile.",
    onSuccess: (r) => setLastOpt(r),
  });
  const apply = useAction(() => api.post("/student/applications", { job_id: id }), {
    success: (r: any) => (r.queued ? "The Application agent is preparing everything. You'll review it before anything is submitted." : "Already being prepared."),
    onSuccess: (r: any) => r.workflow_run_id && setRunId(r.workflow_run_id),
  });
  const [acadOpen, setAcadOpen] = useState(false);
  const track = useAction(() => api.post(`/student/radar/track-job/${id}`), { invalidate: ["/student/radar"], success: "Added to your deadline radar." });
  const save = useAction((status: string) => api.patch(`/student/matches/${q.data?.match?.id}`, { status }), { invalidate: [`/student/jobs/${id}`, "/student/matches"] });

  const wfStatus = wf.data?.status;
  useEffect(() => {
    if (wfStatus && wfStatus !== "queued" && wfStatus !== "running") {
      q.refetch().then((r) => {
        const appId = r.data?.application?.id;
        if (appId) router.push(`/student/applications/${appId}`);
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wfStatus]);

  return (
    <Query q={q}>
      {(d) => {
        const j = d.job;
        const m = d.match;
        const req = j.requirement || {};
        const preparing = !!runId && (!wfStatus || wfStatus === "queued" || wfStatus === "running");
        return (
          <>
            <Link href="/student/matches" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Matched jobs</Link>
            <PageHeader
              title={j.title}
              description={<JobMeta job={j} />}
              actions={
                <>
                  {j.url && <a href={j.url} target="_blank" rel="noopener noreferrer nofollow"><Button variant="ghost" icon={<ExternalLink className="size-4" />}>Original posting</Button></a>}
                  {m && (m.status === "saved" ? <Button onClick={() => save.mutate("new")}>Saved ✓</Button> : <Button onClick={() => save.mutate("saved")}>Save</Button>)}
                  <Link href={`/student/referrals?job=${j.id}`}><Button icon={<Handshake className="size-4" />}>Find a referral</Button></Link>
                  {d.application ? (
                    <Link href={`/student/applications/${d.application.id}`}><Button variant="primary">View application</Button></Link>
                  ) : (
                    <Button variant="primary" icon={<Send className="size-4" />} loading={apply.isPending || preparing} onClick={() => apply.mutate()}>
                      {preparing ? "Preparing…" : "Prepare application"}
                    </Button>
                  )}
                </>
              }
            />
            {j.scam_check && j.scam_check.level !== "low" && <div className="mb-4"><ScamNotice check={j.scam_check} /></div>}
            {wfStatus === "failed" && <div className="mb-4"><Notice tone="bad" title="Preparing the application failed">{wf.data?.error}</Notice></div>}
            {d.application && (
              <div className="mb-4">
                <Notice tone={d.application.approval_status === "pending" ? "warn" : "info"} title={`Application: ${humanize(d.application.status)}`} actions={<Link href={`/student/applications/${d.application.id}`}><Button size="sm">Open</Button></Link>}>
                  {d.application.approval_status === "pending" ? "Prepared and waiting for your approval." : `Approval: ${humanize(d.application.approval_status)}`}
                </Notice>
              </div>
            )}

            <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
              <div className="min-w-0 space-y-6">
                {m ? (
                  <Panel title="How you match" actions={<StatusBadge status={m.recommendation} label={REC_LABEL[m.recommendation]} />}>
                    <ScoreMeter m={m} />
                    <p className="mt-3 text-sm text-ink-2">{m.recommendation_text}</p>
                    {m.mandatory_gaps?.length > 0 && (
                      <div className="mt-3"><Notice tone="bad" title="Mandatory requirements you don't meet yet"><ul className="list-disc pl-4">{m.mandatory_gaps.map((g: string, i: number) => <li key={i}>{g}</li>)}</ul></Notice></div>
                    )}
                    <ul className="mt-3 space-y-1 border-t border-line pt-3 text-sm text-ink-2">
                      {m.explanation?.map((e: string, i: number) => <li key={i}>{e}</li>)}
                    </ul>
                    <div className="mt-3 grid gap-3 sm:grid-cols-2">
                      <div><div className="mb-1 text-xs text-ink-3">You have</div><SkillList skills={m.matched_skills} tone="ok" max={20} /></div>
                      <div><div className="mb-1 text-xs text-ink-3">Missing</div><SkillList skills={[...(m.missing_required ?? []), ...(m.missing_preferred ?? [])]} tone="warn" max={20} /></div>
                    </div>
                  </Panel>
                ) : (
                  <Panel title="How you match"><p className="text-sm text-ink-3">This posting hasn&apos;t been analyzed against your profile yet.</p></Panel>
                )}

                {d.academic_eligibility?.status !== "no_criteria" && d.academic_eligibility && (
                  <Panel
                    title="Academic eligibility"
                    description={STATUS[d.academic_eligibility.status as keyof typeof STATUS]?.label}
                    actions={<Button size="sm" icon={<GraduationCap className="size-3.5" />} onClick={() => setAcadOpen(true)}>Edit my details</Button>}
                  >
                    <EligibilityChecks checks={d.academic_eligibility.checks} />
                    <p className="mt-2 text-xs text-ink-3">Cut-offs are read from the posting text. Confirm them on the employer&apos;s site before applying.</p>
                  </Panel>
                )}

                <Panel title="What the role asks for" description={req.method === "hybrid" ? "Extracted by rules + AI, verified against the posting text" : "Extracted from the posting text"}>
                  <KV rows={[
                    ["Required skills", <SkillList key="r" skills={j.required_skills} max={30} />],
                    ["Preferred skills", <SkillList key="p" skills={j.preferred_skills} max={30} />],
                    ["Education", req.education?.min_level ? `${humanize(req.education.min_level)}${req.education.fields?.length ? ` in ${req.education.fields.join(", ")}` : ""}${req.education.equivalent_experience_ok ? " (or equivalent experience)" : ""}` : "Not specified"],
                    ["Experience", j.experience_min_years != null ? `${j.experience_min_years}${j.experience_max_years != null ? `–${j.experience_max_years}` : "+"} years` : "Not specified"],
                    ["Level", j.experience_level ? humanize(j.experience_level) : "—"],
                    ["Salary", j.salary_text || "Not disclosed"],
                  ]} />
                  {req.eligibility?.length > 0 && (
                    <div className="mt-4">
                      <div className="mb-1 text-xs font-medium text-ink-2">Eligibility conditions</div>
                      <ul className="list-disc space-y-0.5 pl-4 text-sm text-ink-2">{req.eligibility.map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
                    </div>
                  )}
                  {req.responsibilities?.length > 0 && (
                    <div className="mt-4">
                      <div className="mb-1 text-xs font-medium text-ink-2">Responsibilities</div>
                      <ul className="list-disc space-y-0.5 pl-4 text-sm text-ink-2">{req.responsibilities.slice(0, 8).map((x: string, i: number) => <li key={i}>{x}</li>)}</ul>
                    </div>
                  )}
                </Panel>

                <Panel title="Full description" actions={<Button size="sm" variant="ghost" onClick={() => setShowDesc((s) => !s)}>{showDesc ? "Collapse" : "Expand"}</Button>}>
                  <div className={`prose-plain text-sm ${showDesc ? "" : "line-clamp-6"}`}>{j.description_text}</div>
                  {j.source_kind === "greenhouse" || j.source_kind === "lever" ? (
                    <p className="mt-3 text-xs text-ink-3">Source: the employer&apos;s official {humanize(j.source_kind)} job board. Applications are made on the employer&apos;s site.</p>
                  ) : d.job.source_attribution ? <p className="mt-3 text-xs text-ink-3">Source: {d.job.source_attribution}</p> : null}
                </Panel>
              </div>

              <div className="space-y-6">
                {d.closing_date && (
                  <Panel title="Closing date" actions={<Button size="sm" icon={<CalendarPlus className="size-3.5" />} loading={track.isPending} onClick={() => track.mutate()}>Add to radar</Button>}>
                    <p className="num text-lg font-semibold text-ink">{fmtDate(d.closing_date.at, !d.closing_date.all_day)}</p>
                    <p className="text-xs text-ink-3">{d.closing_date.source === "posting" ? "From the job board" : "Read from the posting text"}. You&apos;ll get reminders 3 days and 1 day before.</p>
                  </Panel>
                )}
                <Panel
                  title="ATS estimate"
                  actions={
                    <>
                      <Button size="sm" icon={<Gauge className="size-3.5" />} loading={analyze.isPending} onClick={() => analyze.mutate()}>{d.ats ? "Re-check" : "Check"}</Button>
                      <Button size="sm" variant="primary" icon={<FileCheck2 className="size-3.5" />} loading={optimize.isPending} onClick={() => optimize.mutate()}>Tailor resume</Button>
                    </>
                  }
                >
                  {d.ats ? <AtsReport a={d.ats} disclaimer={d.ats_disclaimer} /> : <p className="text-sm text-ink-3">Check how a typical ATS might read your primary resume for this role, or create a tailored version. Tailoring uses 1 AI credit.</p>}
                </Panel>
                {lastOpt?.version?.changes && <ChangeLog changes={lastOpt.version.changes} />}
                <Panel title="Tailored resumes for this job" flush bodyClass="px-4">
                  {d.versions?.length ? d.versions.map((v: any) => <VersionDownloads key={v.id} v={v} />) : <p className="py-3 text-sm text-ink-3">None yet.</p>}
                </Panel>
                {m && !m.eligible && <Notice tone="bad" title="Not eligible yet">You can still prepare an application, but you don&apos;t meet every mandatory requirement, so we won&apos;t mark it as a recommended fit.</Notice>}
              </div>
            </div>
            <AcademicsModal open={acadOpen} onClose={() => setAcadOpen(false)} invalidate={[`/student/jobs/${id}`]} />
          </>
        );
      }}
    </Query>
  );
}
