"use client";

import Link from "next/link";
import { Button, Notice, PageHeader, Panel, Query, Stat, StatStrip } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function EmployerHome() {
  const { user } = useAuth();
  const q = useApi<any>("/employer/dashboard");
  const reqs = useApi<any[]>("/employer/requirements");
  return (
    <>
      <PageHeader eyebrow={user?.org_name} title="Hiring overview" description="Candidates reach you only through partner agencies, and only after each student consents."
        actions={<><Link href="/employer/jobs"><Button>Post a job</Button></Link><Link href="/employer/requirements/new"><Button variant="primary">New requirement</Button></Link></>} />
      <Query q={q}>
        {(d) => {
          const review = d.recommendations?.sent_to_employer ?? 0;
          return (
            <div className="space-y-6">
              {review > 0 && <Notice title={`${review} new candidate${review > 1 ? "s" : ""} to review`} actions={<Link href="/employer/requirements"><Button size="sm" variant="warn">Review</Button></Link>}>Shared by your partner agencies with the students&apos; consent.</Notice>}
              <StatStrip>
                <Stat label="Active job posts" value={d.active_jobs} />
                <Stat label="Open requirements" value={d.requirements?.open ?? 0} />
                <Stat label="Candidates received" value={d.candidates_received} />
                <Stat label="In interview" value={d.recommendations?.interview ?? 0} />
                <Stat label="Selected" value={d.recommendations?.selected ?? 0} tone="ok" />
                <Stat label="Placed" value={d.recommendations?.placed ?? 0} tone="ok" />
              </StatStrip>
              <div className="grid gap-6 lg:grid-cols-2">
                <Panel title="Requirements" actions={<Link href="/employer/requirements" className="text-sm text-accent hover:underline">All</Link>}>
                  <Query q={reqs} empty={(r) => !r.length && <p className="text-sm text-ink-3">No requirements yet. Create one and share it with a partner agency.</p>}>
                    {(r) => <ul className="divide-y divide-line text-sm">{r.slice(0, 6).map((x) => <li key={x.id} className="flex items-center justify-between gap-2 py-2"><Link href={`/employer/requirements/${x.id}`} className="truncate text-ink hover:text-accent hover:underline">{x.title}</Link><span className="shrink-0 text-xs text-ink-3"><span className="num">{x.candidates}</span> candidates · {humanize(x.status)}</span></li>)}</ul>}
                  </Query>
                </Panel>
                <Panel title="Upcoming interviews" actions={<Link href="/employer/interviews" className="text-sm text-accent hover:underline">All</Link>}>
                  {d.upcoming_interviews.length ? <ul className="divide-y divide-line text-sm">{d.upcoming_interviews.map((x: any) => <li key={x.id} className="flex justify-between gap-2 py-2"><span className="text-ink">{x.title}</span><span className="num text-ink-3">{fmtDate(x.scheduled_at, true)}</span></li>)}</ul> : <p className="text-sm text-ink-3">None scheduled.</p>}
                </Panel>
              </div>
            </div>
          );
        }}
      </Query>
    </>
  );
}
