"use client";

import Link from "next/link";
import { useState } from "react";
import { EmptyState, PageHeader, Panel, Query, StatusBadge, Table, Td, Th } from "@/components/ui";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function InterviewsPage() {
  const q = useApi<any[]>("/student/interviews");
  const [now] = useState(() => Date.now());
  return (
    <>
      <PageHeader title="Interviews" description="Interviews from your applications and your agency. You get a reminder 24 hours before each one." />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No interviews scheduled">Add one from an application, or connect your inbox so invitations are detected automatically.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>When</Th><Th>Interview</Th><Th>Mode</Th><Th>Status</Th></tr></thead>
              <tbody>
                {d.map((x) => (
                  <tr key={x.id} className={new Date(x.scheduled_at).getTime() < now ? "opacity-60" : ""}>
                    <Td className="num whitespace-nowrap">{fmtDate(x.scheduled_at, true)}</Td>
                    <Td>
                      <div className="font-medium text-ink">{x.title}{x.round_name ? ` · ${x.round_name}` : ""}</div>
                      {x.job_title && <div className="text-xs text-ink-3">{x.job_title}{x.company_name ? ` · ${x.company_name}` : ""}</div>}
                      <div className="flex flex-wrap gap-x-3">
                        {x.application_id && <Link className="text-xs text-accent hover:underline" href={`/student/applications/${x.application_id}`}>Open application</Link>}
                        {x.company_name && <Link className="text-xs text-accent hover:underline" href={`/student/playbooks/company?name=${encodeURIComponent(x.company_name)}`}>Company playbook</Link>}
                        {new Date(x.scheduled_at).getTime() < now && <Link className="text-xs text-accent hover:underline" href={`/student/playbooks/share?interview=${x.id}`}>Share how it went</Link>}
                      </div>
                    </Td>
                    <Td>{humanize(x.mode)}{x.location && <div className="max-w-64 truncate text-xs text-ink-3">{x.location.startsWith("http") ? <a href={x.location} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">{x.location}</a> : x.location}</div>}</Td>
                    <Td><StatusBadge status={x.status} /></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
    </>
  );
}
