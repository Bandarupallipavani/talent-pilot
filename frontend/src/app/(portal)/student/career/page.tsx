"use client";

import { ExternalLink, Sparkles } from "lucide-react";
import { Badge, Button, EmptyState, PageHeader, Panel, Query, SkillList } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

function Coverage({ value }: { value: number }) {
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-24 overflow-hidden rounded-full bg-surface-2"><div className="h-full bg-accent" style={{ width: `${Math.max(2, value)}%` }} /></div>
      <span className="num w-9 text-right text-xs text-ink-2">{value}%</span>
    </div>
  );
}

export default function CareerPage() {
  const q = useApi<any>("/student/career/report");
  const gen = useAction(() => api.post("/student/career/report"), { invalidate: ["/student/career/report"], success: "Career report updated from current job-market data." });

  return (
    <>
      <PageHeader
        title="Career intelligence"
        description="Role fit is the share of each role's typical core skills your profile shows. Demand counts come from the active postings TalentPilot has collected — not a forecast."
        actions={<Button variant="primary" icon={<Sparkles className="size-4" />} loading={gen.isPending} onClick={() => gen.mutate()}>{q.data ? "Regenerate" : "Generate report"}</Button>}
      />
      <Query q={q} empty={(d) => !d && <EmptyState title="No report yet" action={<Button variant="primary" loading={gen.isPending} onClick={() => gen.mutate()}>Generate report</Button>}>Needs a parsed resume. Takes a few seconds.</EmptyState>}>
        {(r) => {
          const c = r.content || {};
          const demand = Object.entries(c.market?.demand_for_your_skills ?? {}).sort((a: any, b: any) => b[1] - a[1]) as [string, number][];
          const maxD = Math.max(1, ...demand.map(([, n]) => n));
          return (
            <div className="space-y-6">
              <p className="text-xs text-ink-3">Generated {fmtDate(r.created_at, true)} · {r.method === "hybrid" || r.method === "llm" ? "rules + AI" : "rule-based"} · {c.market?.active_jobs_analyzed ?? 0} active postings analyzed</p>
              <div className="grid gap-6 lg:grid-cols-2">
                <Panel title="Roles that fit you best" flush>
                  <table className="w-full text-sm">
                    <tbody>
                      {(c.recommended_roles ?? []).map((x: any) => (
                        <tr key={x.role} className="border-b border-line last:border-0">
                          <td className="px-4 py-3 align-top">
                            <div className="font-medium text-ink">{x.role}</div>
                            {x.missing_core?.length > 0 && <div className="mt-1 text-xs text-ink-3">Core gaps: {x.missing_core.join(", ")}</div>}
                          </td>
                          <td className="px-4 py-3 align-top"><Coverage value={x.fit} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {c.all_roles?.length > (c.recommended_roles?.length ?? 0) && (
                    <details className="border-t border-line px-4 py-2 text-sm">
                      <summary className="cursor-pointer text-ink-3 hover:text-ink">All roles ({c.all_roles.length})</summary>
                      <ul className="mt-2 space-y-1">{c.all_roles.map((x: any) => <li key={x.role} className="flex items-center justify-between gap-2"><span className="text-ink-2">{x.role}</span><Coverage value={x.fit} /></li>)}</ul>
                    </details>
                  )}
                </Panel>
                <Panel title="Demand for skills you have" description="Number of active postings mentioning each skill">
                  {demand.length ? (
                    <ul className="space-y-1.5 text-sm">
                      {demand.slice(0, 14).map(([s, n]) => (
                        <li key={s} className="grid grid-cols-[9rem_1fr_3rem] items-center gap-2">
                          <span className="truncate text-ink-2">{s}</span>
                          <div className="h-2 rounded-sm bg-surface-2"><div className="h-full rounded-sm bg-accent/70" style={{ width: `${(100 * n) / maxD}%` }} /></div>
                          <span className="num text-right text-xs text-ink-3">{n}</span>
                        </li>
                      ))}
                    </ul>
                  ) : <p className="text-sm text-ink-3">No demand data yet.</p>}
                </Panel>
              </div>

              <Panel title="Skills to learn next" description="Ordered by how many current postings ask for them" flush>
                <table className="w-full text-sm">
                  <thead><tr className="border-b border-line text-xs text-ink-3"><th className="px-4 py-2 text-left font-normal">Skill</th><th className="px-4 py-2 text-right font-normal">Postings</th><th className="px-4 py-2 text-left font-normal">Learning resources</th><th className="px-4 py-2 text-left font-normal">Certifications</th></tr></thead>
                  <tbody>
                    {(c.missing_skills ?? []).map((m: any) => (
                      <tr key={m.skill} className="border-b border-line last:border-0">
                        <td className="px-4 py-2 font-medium text-ink">{m.skill}</td>
                        <td className="num px-4 py-2 text-right text-ink-2">{m.demand_jobs}</td>
                        <td className="px-4 py-2">{m.resources?.length ? m.resources.map((r: any) => <a key={r.url} href={r.url} target="_blank" rel="noopener noreferrer" className="mr-3 inline-flex items-center gap-1 text-accent hover:underline">{r.title}<ExternalLink className="size-3" /></a>) : <span className="text-ink-3">—</span>}</td>
                        <td className="px-4 py-2 text-xs text-ink-2">{m.certifications?.join(", ") || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Panel>

              <div className="grid gap-6 lg:grid-cols-3">
                {(c.roadmap ?? []).map((ph: any) => (
                  <Panel key={ph.phase} title={ph.phase} description={ph.focus}>
                    <ul className="list-disc space-y-1 pl-4 text-sm text-ink-2">{ph.actions?.map((a: string, i: number) => <li key={i}>{a}</li>)}</ul>
                  </Panel>
                ))}
              </div>

              <div className="grid gap-6 lg:grid-cols-2">
                <Panel title="Portfolio projects to build">
                  <div className="space-y-3">{(c.projects ?? []).map((p: any, i: number) => <div key={i}><div className="font-medium text-ink">{p.title} <Badge>{p.for_role}</Badge></div><p className="text-sm text-ink-2">{p.description}</p></div>)}</div>
                </Panel>
                <Panel title="Paths & certifications">
                  <div className="space-y-3 text-sm">
                    {c.career_paths?.length > 0 && <ul className="list-disc space-y-1 pl-4 text-ink-2">{c.career_paths.map((p: string, i: number) => <li key={i}>{p}</li>)}</ul>}
                    <div><div className="mb-1 text-xs text-ink-3">Certifications worth considering</div><SkillList skills={c.certifications} max={10} /></div>
                  </div>
                </Panel>
              </div>
            </div>
          );
        }}
      </Query>
    </>
  );
}
