"use client";

import { useState } from "react";
import { Badge, Button, EmptyState, Modal, PageHeader, Pagination, Panel, Query, Select, StatusBadge, Table, Td, Th } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const WORKFLOWS = ["", "student_onboarding", "student_application", "job_sync", "job_monitor", "job_rematch", "job_reanalyze", "career_report", "agency_requirement", "email_sync", "send_email", "student_email"];

export default function AdminWorkflows() {
  const [f, setF] = useState({ status: "", workflow: "", page: 1 });
  const q = useApi<Paged<any> & { by_status: Record<string, number> }>("/admin/workflows", { status: f.status || undefined, workflow: f.workflow || undefined, page: f.page, size: 30 }, { refetchInterval: 10000 } as any);
  const [open, setOpen] = useState<any>(null);
  const inv = ["/admin/workflows", "/admin/overview"];
  const retry = useAction((id: string) => api.post(`/admin/workflows/${id}/retry`), { invalidate: inv, success: "Re-queued." });
  const cancel = useAction((id: string) => api.post(`/admin/workflows/${id}/cancel`), { invalidate: inv, success: "Cancelled." });
  return (
    <>
      <PageHeader title="Workflows" description="Durable multi-step runs. Failed steps retry with backoff; interactive work runs ahead of background syncs." />
      <Query q={q}>
        {(d) => (
          <>
            <div className="mb-3 flex flex-wrap items-center gap-2">
              {Object.entries(d.by_status).map(([k, v]) => (
                <button key={k} type="button" onClick={() => setF({ ...f, status: f.status === k ? "" : k, page: 1 })}>
                  <Badge tone={f.status === k ? "accent" : k === "failed" ? "bad" : k === "waiting_approval" ? "warn" : "neutral"}>{humanize(k)} <span className="num">{v}</span></Badge>
                </button>
              ))}
              <Select aria-label="Workflow" className="ml-auto h-8 w-56 text-sm" value={f.workflow} onChange={(e) => setF({ ...f, workflow: e.target.value, page: 1 })} options={WORKFLOWS.map((w) => ({ value: w, label: w ? humanize(w) : "All workflows" }))} />
            </div>
            <Panel flush>
              {d.items.length ? (
                <>
                  <Table>
                    <thead><tr><Th>Created</Th><Th>Workflow</Th><Th>Step</Th><Th className="text-right">Attempts</Th><Th>Status</Th><Th /></tr></thead>
                    <tbody>
                      {d.items.map((w) => (
                        <tr key={w.id}>
                          <Td className="num whitespace-nowrap text-ink-3">{fmtDate(w.created_at, true)}</Td>
                          <Td><button type="button" className="text-ink hover:text-accent hover:underline" onClick={() => setOpen(w)}>{humanize(w.workflow)}</button>{w.priority === 0 && <Badge tone="info" className="ml-2">interactive</Badge>}{w.error && <div className="max-w-md truncate text-xs text-bad" title={w.error}>{w.error}</div>}</Td>
                          <Td className="text-ink-2">{w.steps?.[w.current_step]?.name ? humanize(w.steps[w.current_step].name) : `${w.current_step}/${w.steps?.length ?? 0}`}</Td>
                          <Td className="num text-right">{w.attempts}/{w.max_attempts}</Td>
                          <Td><StatusBadge status={w.status} />{w.status === "queued" && w.attempts > 0 && <div className="text-xs text-ink-3">retry {timeAgo(w.next_attempt_at)}</div>}</Td>
                          <Td className="text-right whitespace-nowrap">
                            {["failed", "cancelled"].includes(w.status) && <Button size="sm" onClick={() => retry.mutate(w.id)}>Retry</Button>}
                            {!["completed", "cancelled"].includes(w.status) && <Button size="sm" variant="ghost" onClick={() => cancel.mutate(w.id)}>Cancel</Button>}
                          </Td>
                        </tr>
                      ))}
                    </tbody>
                  </Table>
                  <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={(p) => setF({ ...f, page: p })} /></div>
                </>
              ) : <EmptyState title="No workflows match" />}
            </Panel>
          </>
        )}
      </Query>
      <Modal open={!!open} onClose={() => setOpen(null)} wide title={open ? humanize(open.workflow) : ""}>
        {open && (
          <div className="space-y-3 text-sm">
            <ol className="space-y-2">
              {open.steps?.map((s: any, i: number) => (
                <li key={i} className="rounded-md border border-line p-2">
                  <div className="flex items-center justify-between gap-2"><span className="font-medium text-ink">{i + 1}. {humanize(s.name)} <span className="text-xs font-normal text-ink-3">({humanize(s.agent ?? "")})</span></span><StatusBadge status={s.status ?? "pending"} /></div>
                  {s.result && <pre className="mt-1 max-h-32 overflow-auto text-xs text-ink-3">{JSON.stringify(s.result, null, 2)}</pre>}
                </li>
              ))}
            </ol>
            {open.error && <pre className="max-h-40 overflow-auto rounded-md bg-bad-soft p-2 text-xs text-bad">{open.error}</pre>}
          </div>
        )}
      </Modal>
    </>
  );
}
