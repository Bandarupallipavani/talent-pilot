"use client";

import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { Badge, KV, PageHeader, Panel, Query, Stat, StatStrip } from "@/components/ui";
import { fmtDate, humanize, money } from "@/lib/format";
import { useApi } from "@/lib/hooks";

function sum(o?: Record<string, number>) {
  return Object.values(o ?? {}).reduce((a, b) => a + b, 0);
}

const INTEGRATION_LABELS: Record<string, string> = {
  llm_claude: "Claude (LLM)", embeddings_local: "Embeddings", gmail_oauth: "Gmail OAuth", smtp: "SMTP email",
  razorpay: "Razorpay", clamav: "ClamAV scanning", web_push_vapid: "Web push",
};

/** Every day of the last 30, so quiet days show as gaps rather than disappearing. */
function last30(rows: { date: string; count: number }[]) {
  const by = new Map(rows.map((r) => [r.date.slice(0, 10), r.count]));
  const out: { date: string; count: number }[] = [];
  const today = new Date();
  for (let i = 29; i >= 0; i--) {
    const d = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() - i)).toISOString().slice(0, 10);
    out.push({ date: d, count: by.get(d) ?? 0 });
  }
  return out;
}

const shortDate = (v: string) => fmtDate(v).replace(/,? \d{4}$/, "");

export default function AdminHome() {
  const q = useApi<any>("/admin/overview");
  const h = useApi<any>("/admin/health", undefined, { refetchInterval: 30000 } as any);
  return (
    <>
      <PageHeader title="Platform overview" description="Users, agents and integrations across every tenant." />
      <Query q={q}>
        {(d) => (
          <div className="space-y-6">
            <StatStrip>
              <Stat label="Users" value={sum(d.users)} sub={Object.entries(d.users).map(([k, v]) => `${v} ${humanize(k).toLowerCase()}`).join(" · ")} />
              <Stat label="Organizations" value={sum(d.organizations)} sub={`${d.organizations.agency ?? 0} agencies · ${d.organizations.employer ?? 0} employers`} />
              <Stat label="Active jobs" value={d.jobs_active.toLocaleString()} sub={`${d.jobs_total.toLocaleString()} collected`} />
              <Stat label="Agent runs (24h)" value={d.executions_24h} />
              <Stat label="Agent failures (24h)" value={d.failures_24h} tone={d.failures_24h ? "bad" : undefined} />
              <Stat label="Revenue (all time)" value={money(d.revenue_minor_total)} />
            </StatStrip>
            <div className="grid gap-6 lg:grid-cols-[1fr_24rem]">
              <Panel title="Sign-ups, last 30 days">
                {d.signups_30d.length ? (
                  <div className="h-48">
                    <ResponsiveContainer>
                      <BarChart data={last30(d.signups_30d)} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
                        <XAxis dataKey="date" tickFormatter={shortDate} tick={{ fontSize: 11, fill: "var(--ink-3)" }} axisLine={false} tickLine={false} minTickGap={24} />
                        <Tooltip cursor={{ fill: "var(--surface-2)" }} labelFormatter={(v) => fmtDate(String(v))} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", fontSize: 12 }} />
                        <Bar dataKey="count" name="Sign-ups" fill="var(--accent)" radius={[2, 2, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                ) : <p className="text-sm text-ink-3">No sign-ups in the last 30 days.</p>}
                <div className="mt-3 flex flex-wrap gap-2 border-t border-line pt-3 text-xs">
                  {Object.entries(d.workflows).map(([k, v]) => <Badge key={k} tone={k === "failed" ? "bad" : k === "waiting_approval" ? "warn" : "neutral"}>{humanize(k)} <span className="num">{String(v)}</span></Badge>)}
                </div>
              </Panel>
              <Panel title="System health" description="Refreshes every 30 seconds">
                <Query q={h}>
                  {(x) => (
                    <div className="space-y-4">
                      <KV rows={[
                        ["Database", <Badge key="db" tone={x.database === "ok" ? "ok" : "bad"}>{x.database}</Badge>],
                        ["Redis", <Badge key="r" tone={x.redis === "ok" ? "ok" : "bad"}>{x.redis}</Badge>],
                        ["Worker", <Badge key="w" tone={x.worker === "ok" ? "ok" : "bad"}>{x.worker ?? "unknown"}</Badge>],
                        ["Queue depth", <span key="q" className="num">{x.queue_depth}</span>],
                      ]} />
                      <div>
                        <div className="mb-1 text-xs font-medium text-ink-2">Integrations</div>
                        <ul className="space-y-1 text-xs">
                          {Object.entries(x.integrations as Record<string, string>).map(([k, v]) => (
                            <li key={k} className="flex items-start justify-between gap-2">
                              <span className="shrink-0 text-ink-2">{INTEGRATION_LABELS[k] ?? humanize(k)}</span>
                              <span className={`text-right ${v.startsWith("not_") || v === "disabled" ? "text-warn" : v.includes("not verified") ? "text-ink-2" : "text-ok"}`}>{v.replace(/_/g, " ")}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </Query>
              </Panel>
            </div>
          </div>
        )}
      </Query>
    </>
  );
}
