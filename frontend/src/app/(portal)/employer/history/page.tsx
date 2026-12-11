"use client";

import { EmptyState, PageHeader, Panel, Query, Table, Td, Th } from "@/components/ui";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function EmployerHistory() {
  const q = useApi<any[]>("/employer/history");
  return (
    <>
      <PageHeader title="Hiring history" description="An audit trail of your organization's hiring actions (latest 200)." />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="Nothing recorded yet" />}>
          {(d) => (
            <Table>
              <thead><tr><Th>When</Th><Th>Action</Th><Th>Target</Th><Th>Details</Th></tr></thead>
              <tbody>
                {d.map((x) => (
                  <tr key={x.id}>
                    <Td className="num whitespace-nowrap text-ink-3">{fmtDate(x.at, true)}</Td>
                    <Td className="text-ink">{humanize(x.action.replace(/\./g, " "))}</Td>
                    <Td className="text-ink-3">{x.target_type ? humanize(x.target_type) : "—"}</Td>
                    <Td className="max-w-80 truncate text-xs text-ink-3">{Object.entries(x.detail ?? {}).map(([k, v]) => `${humanize(k)}: ${String(v)}`).join(" · ") || "—"}</Td>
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
