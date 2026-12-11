"use client";

import Link from "next/link";
import { useState } from "react";
import { EmptyState, PageHeader, Panel, Query, StatusBadge, Table, Tabs, Td, Th } from "@/components/ui";
import { fmtDate, timeAgo } from "@/lib/format";
import { useApi } from "@/lib/hooks";

const GROUPS = {
  all: { label: "All", match: () => true },
  approval: { label: "Needs your approval", match: (a: any) => a.approval_status === "pending" },
  ready: { label: "Approved, not yet submitted", match: (a: any) => a.approval_status === "approved" && !a.submitted_at },
  active: { label: "In progress", match: (a: any) => ["applied", "under_review", "shortlisted", "interview_scheduled", "selected", "offer_received"].includes(a.status) },
  closed: { label: "Closed", match: (a: any) => ["rejected", "joined", "withdrawn"].includes(a.status) },
} as const;
type G = keyof typeof GROUPS;

export default function ApplicationsPage() {
  const apps = useApi<any[]>("/student/applications");
  const [tab, setTab] = useState<G>("all");
  const count = (g: G) => (apps.data ?? []).filter(GROUPS[g].match).length;

  return (
    <>
      <PageHeader
        title="Applications"
        description="Agents prepare applications; you approve each one, then submit it on the employer's site and record the confirmation here. Nothing is submitted on your behalf without approval."
      />
      <Tabs
        value={tab}
        onChange={setTab}
        tabs={(Object.keys(GROUPS) as G[]).map((g) => ({ id: g, label: <>{GROUPS[g].label} <span className="num ml-1 text-ink-3">{count(g)}</span></> }))}
      />
      <Panel flush>
        <Query q={apps} empty={(d) => !d.filter(GROUPS[tab].match).length && <EmptyState title="Nothing here">Open a matched job and choose “Prepare application” to start one.</EmptyState>}>
          {(d) => (
            <Table>
              <thead>
                <tr><Th>Role</Th><Th>Stage</Th><Th>Approval</Th><Th>Submitted</Th><Th>Updated</Th></tr>
              </thead>
              <tbody>
                {d.filter(GROUPS[tab].match).map((a) => (
                  <tr key={a.id} className={a.approval_status === "pending" ? "bg-warn-soft/40" : "hover:bg-surface-2/50"}>
                    <Td className={a.approval_status === "pending" ? "border-l-4 border-l-warn" : ""}>
                      <Link href={`/student/applications/${a.id}`} className="font-medium text-ink hover:text-accent hover:underline">{a.job.title}</Link>
                      <div className="text-xs text-ink-3">{a.job.company_name}{a.job.location ? ` · ${a.job.location}` : ""}</div>
                    </Td>
                    <Td><StatusBadge status={a.status} /></Td>
                    <Td><StatusBadge status={a.approval_status} /></Td>
                    <Td className="whitespace-nowrap">{a.submitted_at ? fmtDate(a.submitted_at) : "—"}{a.confirmation_ref && <div className="num text-xs text-ink-3">{a.confirmation_ref}</div>}</Td>
                    <Td className="whitespace-nowrap text-ink-3">{timeAgo(a.updated_at)}</Td>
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
