"use client";

import { useState } from "react";
import { EmptyState, Field, Input, PageHeader, Pagination, Panel, Query, Table, Td, Th } from "@/components/ui";
import type { Paged } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function AdminAudit() {
  const [f, setF] = useState({ action: "", page: 1 });
  const q = useApi<Paged<any>>("/admin/audit", { action: f.action || undefined, page: f.page, size: 50 });
  return (
    <>
      <PageHeader title="Audit log" description="Security-relevant actions by people and agents: sign-ins, consent decisions, approvals, sharing, exports and admin changes." />
      <div className="mb-3"><Field label="Filter by action" className="w-72"><Input value={f.action} onChange={(e) => setF({ action: e.target.value, page: 1 })} placeholder="consent, email., auth.login…" /></Field></div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.items.length && <EmptyState title="No entries match" />}>
          {(d) => (
            <>
              <Table>
                <thead><tr><Th>When</Th><Th>Action</Th><Th>Actor</Th><Th>Target</Th><Th>Details</Th><Th>IP</Th></tr></thead>
                <tbody>
                  {d.items.map((x) => (
                    <tr key={x.id}>
                      <Td className="num whitespace-nowrap text-ink-3">{fmtDate(x.at, true)}</Td>
                      <Td className="num text-xs text-ink">{x.action}</Td>
                      <Td className="num text-xs text-ink-3">{x.actor_agent ? `${humanize(x.actor_agent)} agent` : x.actor_user_id ? x.actor_user_id.slice(0, 8) : "system"}</Td>
                      <Td className="text-xs text-ink-3">{x.target_type ? `${humanize(x.target_type)} ${x.target_id ? x.target_id.slice(0, 8) : ""}` : "—"}</Td>
                      <Td className="max-w-md truncate text-xs text-ink-2" title={JSON.stringify(x.detail)}>{Object.entries(x.detail ?? {}).map(([k, v]) => `${k}=${typeof v === "object" ? JSON.stringify(v) : String(v)}`).join("  ") || "—"}</Td>
                      <Td className="num text-xs text-ink-3">{x.ip ?? "—"}</Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={(p) => setF({ ...f, page: p })} /></div>
            </>
          )}
        </Query>
      </Panel>
    </>
  );
}
