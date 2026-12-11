"use client";

import { RefreshCw, Upload } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { MatchRow } from "@/components/jobs";
import { Button, EmptyState, FileButton, KV, Notice, PageHeader, Panel, Query, ScoreLegend, Stat, StatStrip } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const ACCEPT = ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";

export default function StudentHome() {
  const { user } = useAuth();
  const router = useRouter();
  const dash = useApi<any>("/student/dashboard");
  const pendingApps = useApi<any[]>("/student/applications", { status: "awaiting_approval" });
  const consents = useApi<any[]>("/student/consents");
  const upload = useAction((f: File) => api.upload("/student/resumes", f), {
    invalidate: ["/student/resumes", "/student/dashboard"],
    success: "Resume uploaded — the Resume Intelligence agent is reading it now.",
    onSuccess: () => router.push("/student/resumes"),
  });
  const refresh = useAction(() => api.post("/student/matches/refresh"), {
    invalidate: ["/student/matches", "/student/dashboard"],
    success: (r: any) => (r.queued ? "Re-matching queued. New scores will appear shortly." : "A re-match is already running."),
  });
  const runMonitor = useAction(() => api.post("/student/monitor/run"), { success: "Job monitor queued — you'll be notified about new matches." });
  const pendingConsents = (consents.data ?? []).filter((c) => c.status === "pending");

  return (
    <>
      <PageHeader
        eyebrow={fmtDate(new Date().toISOString())}
        title={`Hello, ${user?.full_name.split(" ")[0] ?? ""}`}
        description="Your matches, what needs your decision, and what the agents did since you last looked."
        actions={
          <>
            <Button icon={<RefreshCw className="size-4" />} loading={refresh.isPending} onClick={() => refresh.mutate()}>Re-match jobs</Button>
            <FileButton accept={ACCEPT} onFile={(f) => upload.mutate(f)} loading={upload.isPending}><Upload className="size-4" /> Upload resume</FileButton>
          </>
        }
      />

      <div className="mb-6 space-y-2">
        {(pendingApps.data ?? []).map((a) => (
          <Notice key={a.id} title={`Approve your application to ${a.job.title} at ${a.job.company_name}`} actions={<Link href={`/student/applications/${a.id}`}><Button variant="warn" size="sm">Review & approve</Button></Link>}>
            The application is prepared with a tailored resume and cover letter. Nothing is sent until you approve it.
          </Notice>
        ))}
        {pendingConsents.map((c) => (
          <Notice key={c.id} title={c.scope === "agency_management" ? `${c.grantee_name} wants to manage your placement` : `Share your profile for ${c.requirement_title ?? "a role"}?`} actions={<Link href="/settings?tab=privacy"><Button variant="warn" size="sm">Decide</Button></Link>}>
            {c.purpose}
          </Notice>
        ))}
      </div>

      <Query q={dash}>
        {(d) =>
          !d.has_resume ? (
            <Panel>
              <EmptyState
                title="Start by uploading your resume"
                icon={<Upload className="size-6" />}
                action={<FileButton accept={ACCEPT} onFile={(f) => upload.mutate(f)} loading={upload.isPending}>Upload PDF or DOCX</FileButton>}
              >
                We read it (never shared without your consent), build your skills profile with evidence from the document, and start
                matching you to jobs from official employer job boards. Files are scanned for malware and stored encrypted.
              </EmptyState>
            </Panel>
          ) : (
            <div className="space-y-6">
              <StatStrip>
                <Stat label="Profile completeness" value={`${d.profile_completion}%`} tone={d.profile_completion < 70 ? "warn" : undefined} sub={d.missing_sections?.length ? `${d.missing_sections.length} to improve` : "Complete"} />
                <Stat label="Best match" value={d.best_job_match ?? "—"} sub={d.avg_job_match ? `Average ${Math.round(d.avg_job_match)}` : undefined} />
                <Stat label="New opportunities" value={d.new_opportunities} sub={`${d.total_jobs_discovered} matched in total`} />
                <Stat label="Awaiting your approval" value={d.applications_prepared} tone={d.applications_prepared ? "warn" : undefined} />
                <Stat label="Applied" value={d.applications_submitted} sub={d.shortlisted ? `${d.shortlisted} shortlisted` : undefined} />
                <Stat label="Interviews" value={d.interviews_scheduled} sub={d.offers_received ? `${d.offers_received} offers` : undefined} />
              </StatStrip>

              <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
                <Panel title="Top matches" description={<ScoreLegend />} flush actions={<Link href="/student/matches" className="text-sm text-accent hover:underline">All matches</Link>}>
                  {d.top_matches?.length ? (
                    <ul>{d.top_matches.map((m: any) => <MatchRow key={m.id} m={m} />)}</ul>
                  ) : (
                    <EmptyState title="No matches yet">The Job Discovery agent syncs official job boards continuously. Try re-matching in a few minutes, or widen your preferences.</EmptyState>
                  )}
                </Panel>

                <div className="space-y-6">
                  <Panel title="Job monitor" actions={<Button size="sm" loading={runMonitor.isPending} onClick={() => runMonitor.mutate()}>Run now</Button>}>
                    {d.monitor ? (
                      <KV rows={[
                        ["Status", d.monitor.enabled ? "On" : "Paused"],
                        ["Checks", `Every ${d.monitor.frequency_minutes} min`],
                        ["Alert threshold", `Match ≥ ${d.monitor.min_match_score}`],
                        ["Last run", timeAgo(d.monitor.last_run_at)],
                        ["Next run", fmtDate(d.monitor.next_run_at, true)],
                      ]} />
                    ) : <p className="text-sm text-ink-3">No monitor configured.</p>}
                    <Link href="/settings?tab=monitor" className="mt-3 block text-xs text-accent hover:underline">Change monitor settings</Link>
                  </Panel>

                  {d.missing_sections?.length > 0 && (
                    <Panel title="Strengthen your profile">
                      <ul className="space-y-2 text-sm">
                        {d.missing_sections.map((s: any, i: number) => (
                          <li key={i} className="border-l-2 border-warn pl-3">
                            <div className="font-medium text-ink">{humanize(s.field)}</div>
                            <div className="text-xs text-ink-3">{s.message}</div>
                          </li>
                        ))}
                      </ul>
                    </Panel>
                  )}

                  {d.discovery_trend?.length > 1 && (
                    <Panel title="Jobs discovered" description="New postings matched to you per day">
                      <div className="h-28">
                        <ResponsiveContainer width="100%" height="100%">
                          <AreaChart data={d.discovery_trend} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
                            <XAxis dataKey="date" hide />
                            <Tooltip contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", fontSize: 12 }} labelFormatter={(v) => fmtDate(String(v))} />
                            <Area dataKey="count" name="Jobs" stroke="var(--accent)" fill="var(--accent-soft)" strokeWidth={1.5} type="monotone" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </Panel>
                  )}
                </div>
              </div>
            </div>
          )
        }
      </Query>
    </>
  );
}
