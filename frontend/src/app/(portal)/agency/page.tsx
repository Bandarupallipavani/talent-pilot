"use client";

import Link from "next/link";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { Button, EmptyState, Notice, PageHeader, Panel, Query, Stat, StatStrip } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import { SL_ORDER } from "@/components/agency";

export default function AgencyHome() {
  const { user } = useAuth();
  const q = useApi<any>("/agency/dashboard");
  return (
    <>
      <PageHeader eyebrow={user?.org_name} title="Placement overview" description="Students, open requirements, and what's waiting on a human."
        actions={<><Link href="/agency/students"><Button>Add student</Button></Link><Link href="/agency/requirements/new"><Button variant="primary">New requirement</Button></Link></>} />
      <Query q={q}>
        {(d) => {
          const pipe = SL_ORDER.map((s) => ({ s, n: d.pipeline?.[s] ?? 0 })).filter((x) => x.n > 0);
          const maxP = Math.max(1, ...pipe.map((x) => x.n));
          return (
            <div className="space-y-6">
              {d.drafts_pending_approval > 0 && (
                <Notice title={`${d.drafts_pending_approval} email${d.drafts_pending_approval > 1 ? "s" : ""} waiting for approval`} actions={<Link href="/inbox?tab=drafts"><Button size="sm" variant="warn">Review</Button></Link>}>
                  Drafted by the HR Communication agent. Nothing is sent until someone approves it.
                </Notice>
              )}
              <StatStrip>
                <Stat label="Students" value={d.students} />
                <Stat label="Placed" value={d.placed} sub={`${d.placement_rate}% placement rate`} tone="ok" />
                <Stat label="Open requirements" value={d.open_requirements} />
                <Stat label="Drafts to approve" value={d.drafts_pending_approval} tone={d.drafts_pending_approval ? "warn" : undefined} />
                <Stat label="Emails sent" value={d.emails_sent} />
                <Stat label="HR messages" value={d.hr_messages_received} />
              </StatStrip>
              <div className="grid gap-6 lg:grid-cols-2">
                <Panel title="Candidate pipeline" description="Eligible and ineligible shortlist entries by stage" actions={<Link href="/agency/pipeline" className="text-sm text-accent hover:underline">Open board</Link>}>
                  {pipe.length ? (
                    <ul className="space-y-1.5 text-sm">
                      {pipe.map(({ s, n }) => (
                        <li key={s} className="grid grid-cols-[9rem_1fr_2.5rem] items-center gap-2">
                          <span className="truncate text-ink-2">{humanize(s)}</span>
                          <div className="h-2 rounded-sm bg-surface-2"><div className="h-full rounded-sm bg-accent/70" style={{ width: `${(100 * n) / maxP}%` }} /></div>
                          <span className="num text-right text-ink-2">{n}</span>
                        </li>
                      ))}
                    </ul>
                  ) : <EmptyState title="No candidates in the pipeline">Create a requirement and run matching.</EmptyState>}
                </Panel>
                <Panel title="Upcoming interviews" actions={<Link href="/agency/interviews" className="text-sm text-accent hover:underline">All</Link>}>
                  {d.upcoming_interviews.length ? (
                    <ul className="divide-y divide-line text-sm">{d.upcoming_interviews.map((x: any) => <li key={x.id} className="flex justify-between gap-2 py-2"><span className="text-ink">{x.title}</span><span className="num text-ink-3">{fmtDate(x.scheduled_at, true)}</span></li>)}</ul>
                  ) : <p className="text-sm text-ink-3">None scheduled.</p>}
                </Panel>
                <Panel title="Most common skills among your students">
                  {d.top_skills.length ? <div className="flex flex-wrap gap-1.5">{d.top_skills.map((s: any) => <span key={s.skill} className="rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink">{s.skill} <span className="num text-ink-3">{s.count}</span></span>)}</div> : <p className="text-sm text-ink-3">Skills appear once students&apos; resumes are parsed.</p>}
                </Panel>
                <Panel title="Placements by month">
                  {d.placements_by_month.length ? (
                    <div className="h-40">
                      <ResponsiveContainer>
                        <BarChart data={d.placements_by_month.map((x: any) => ({ ...x, label: fmtDate(x.month).replace(/^\d+ /, "") }))} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
                          <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--ink-3)" }} axisLine={false} tickLine={false} />
                          <Tooltip cursor={{ fill: "var(--surface-2)" }} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", fontSize: 12 }} />
                          <Bar dataKey="count" name="Placements" fill="var(--accent)" radius={[2, 2, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  ) : <p className="text-sm text-ink-3">No placements recorded yet.</p>}
                </Panel>
              </div>
            </div>
          );
        }}
      </Query>
    </>
  );
}
