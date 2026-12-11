"use client";

import { useState } from "react";
import { Badge, EmptyState, Notice, PageHeader, Pagination, Panel, Query, Select, StatusBadge, Table, Td, Th, Toggle } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

export default function AdminAgents() {
  const q = useApi<any[]>("/admin/agents");
  const [f, setF] = useState({ agent: "", status: "", page: 1 });
  const ex = useApi<Paged<any>>("/admin/executions", { agent: f.agent || undefined, status: f.status || undefined, page: f.page, size: 30 });
  const patch = useAction(({ key, body }: { key: string; body: any }) => api.patch(`/admin/agents/${key}`, body), { invalidate: ["/admin/agents"], success: "Agent configuration saved." });
  const llm = q.data?.[0]?.llm_available;
  return (
    <>
      <PageHeader title="AI agents" description="Each agent runs deterministic rules first; the LLM is an optional layer that's validated against the source data." />
      {q.data && !llm && <div className="mb-4"><Notice tone="info" title="Claude isn't configured on this server">Agents run on their rule-based engines. Set ANTHROPIC_API_KEY to enable the AI layer.</Notice></div>}
      <Query q={q}>
        {(d) => (
          <div className="mb-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {d.map((a) => (
              <section key={a.key} className={`rounded-lg border bg-surface p-4 shadow-panel ${a.enabled ? "border-line" : "border-line opacity-70"}`}>
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-semibold text-ink">{a.name}</h3>
                  {a.failures_7d > 0 && <Badge tone="bad">{a.failures_7d} failed</Badge>}
                </div>
                <p className="mt-1 line-clamp-3 text-xs text-ink-3">{a.description}</p>
                <dl className="mt-3 grid grid-cols-3 gap-2 text-xs">
                  <div><dt className="text-ink-3">Runs 7d</dt><dd className="num font-medium text-ink">{a.runs_7d}</dd></div>
                  <div><dt className="text-ink-3">Success</dt><dd className="num font-medium text-ink">{a.success_rate != null ? `${a.success_rate}%` : "—"}</dd></div>
                  <div><dt className="text-ink-3">Avg time</dt><dd className="num font-medium text-ink">{a.avg_ms != null ? `${a.avg_ms} ms` : "—"}</dd></div>
                </dl>
                {a.human_approval?.length > 0 && <p className="mt-2 text-xs text-warn">Needs human approval for: {a.human_approval.map(humanize).join(", ")}</p>}
                <div className="mt-2 divide-y divide-line border-t border-line">
                  <Toggle label="Enabled" checked={a.enabled} onChange={(v) => patch.mutate({ key: a.key, body: { enabled: v } })} />
                  <Toggle label="Use AI layer" hint={a.llm_available ? `${a.tokens_7d.toLocaleString()} tokens in 7 days` : "Not configured"} disabled={!a.llm_available} checked={a.use_llm && a.llm_available} onChange={(v) => patch.mutate({ key: a.key, body: { use_llm: v } })} />
                </div>
              </section>
            ))}
          </div>
        )}
      </Query>
      <Panel title="Recent executions" flush actions={<div className="flex gap-2">
        <Select aria-label="Agent" className="h-7 w-44 text-xs" value={f.agent} onChange={(e) => setF({ ...f, agent: e.target.value, page: 1 })} options={[{ value: "", label: "All agents" }, ...(q.data ?? []).map((a) => ({ value: a.key, label: a.name }))]} />
        <Select aria-label="Status" className="h-7 w-32 text-xs" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value, page: 1 })} options={["", "completed", "failed", "running"]} />
      </div>}>
        <Query q={ex} empty={(d) => !d.items.length && <EmptyState title="No executions" />}>
          {(d) => (
            <>
              <Table>
                <thead><tr><Th>When</Th><Th>Agent · action</Th><Th>Method</Th><Th className="text-right">Duration</Th><Th className="text-right">Tokens</Th><Th>Status</Th></tr></thead>
                <tbody>
                  {d.items.map((x) => (
                    <tr key={x.id}>
                      <Td className="num whitespace-nowrap text-ink-3">{fmtDate(x.started_at, true)}</Td>
                      <Td><span className="text-ink">{humanize(x.agent)}</span> <span className="text-ink-3">· {humanize(x.action)}</span>{x.error && <div className="max-w-md truncate text-xs text-bad" title={x.error}>{x.error}</div>}</Td>
                      <Td>{x.method ? humanize(x.method) : "—"}</Td>
                      <Td className="num text-right">{x.duration_ms != null ? `${x.duration_ms} ms` : "—"}</Td>
                      <Td className="num text-right">{x.llm_input_tokens + x.llm_output_tokens || "—"}</Td>
                      <Td><StatusBadge status={x.status} /></Td>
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
