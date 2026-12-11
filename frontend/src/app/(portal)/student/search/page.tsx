"use client";

import Link from "next/link";
import { useState } from "react";
import { JobMeta } from "@/components/jobs";
import { Badge, Checkbox, EmptyState, Input, PageHeader, Pagination, Panel, Query, Select, SkillList } from "@/components/ui";
import type { Paged } from "@/lib/api";
import { humanize, timeAgo } from "@/lib/format";
import { useApi } from "@/lib/hooks";

const SOURCE_LABEL: Record<string, string> = { greenhouse: "Greenhouse job board", lever: "Lever job board", employer: "Posted on TalentPilot", remotive: "Remotive", arbeitnow: "Arbeitnow" };

export default function SearchPage() {
  const [f, setF] = useState({ q: "", location: "", work_mode: "", employment_type: "", experience_level: "", source: "", posted_within_days: "", sort: "recent", fresher: false, skill: [] as string[] });
  const [page, setPage] = useState(1);
  const jobs = useApi<Paged<any>>("/jobs", { ...f, fresher: f.fresher || undefined, page, size: 20 }, { placeholderData: (p: any) => p } as any);
  const facets = useApi<any>("/jobs/facets");
  const radar = useApi<any[]>("/jobs/startup-radar");
  const set = (k: string, v: unknown) => { setPage(1); setF({ ...f, [k]: v }); };
  const upd = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => set(k, e.target.value);
  const fc = facets.data;
  const opts = (o?: Record<string, number>, any = "Any") => [{ value: "", label: any }, ...Object.entries(o ?? {}).filter(([k]) => k !== "None").map(([k, n]) => ({ value: k, label: `${humanize(k)} (${n})` }))];

  return (
    <>
      <PageHeader
        title="Search all jobs"
        description={fc ? `${fc.total_active.toLocaleString()} active postings from official employer job boards and employers on TalentPilot · ${fc.new_last_24h} new in the last 24 hours.` : "Postings from official employer job boards and employers on TalentPilot."}
      />
      <div className="grid gap-6 lg:grid-cols-[1fr_17rem]">
        <div className="min-w-0">
          <div className="mb-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            <Input className="sm:col-span-2" placeholder="Title, company or keyword" value={f.q} onChange={upd("q")} aria-label="Keyword" />
            <Input placeholder="Location" value={f.location} onChange={upd("location")} aria-label="Location" />
            <Select aria-label="Posted within" value={f.posted_within_days} onChange={upd("posted_within_days")} options={[{ value: "", label: "Any time" }, { value: "1", label: "Last 24 hours" }, { value: "7", label: "Last 7 days" }, { value: "30", label: "Last 30 days" }]} />
            <Select aria-label="Work mode" value={f.work_mode} onChange={upd("work_mode")} options={opts(fc?.work_mode, "Any work mode")} />
            <Select aria-label="Employment type" value={f.employment_type} onChange={upd("employment_type")} options={opts(fc?.employment_type, "Any type")} />
            <Select aria-label="Experience level" value={f.experience_level} onChange={upd("experience_level")} options={opts(fc?.experience_level, "Any level")} />
            <Select aria-label="Sort" value={f.sort} onChange={upd("sort")} options={[{ value: "recent", label: "Most recent" }, { value: "title", label: "Title A–Z" }]} />
          </div>
          <div className="mb-3 flex flex-wrap items-center gap-3">
            <Checkbox label="Fresher-friendly only" checked={f.fresher} onChange={(v) => set("fresher", v)} />
            {f.skill.map((s) => (
              <button key={s} onClick={() => set("skill", f.skill.filter((x) => x !== s))} className="rounded border border-accent bg-accent-soft px-1.5 py-0.5 text-xs text-accent" aria-label={`Remove skill filter ${s}`}>{s} ×</button>
            ))}
          </div>
          <Panel flush>
            <Query q={jobs} empty={(d) => !d.items.length && <EmptyState title="No jobs match these filters" />}>
              {(d) => (
                <>
                  <ul>
                    {d.items.map((j) => (
                      <li key={j.id} className="border-b border-line px-4 py-3 last:border-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <Link href={`/student/jobs/${j.id}`} className="font-medium text-ink hover:text-accent hover:underline">{j.title}</Link>
                          {j.experience_level && <Badge>{humanize(j.experience_level)}</Badge>}
                          {j.salary_text && <Badge tone="ok">{j.salary_text}</Badge>}
                        </div>
                        <div className="mt-1"><JobMeta job={j} /></div>
                        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                          <SkillList skills={j.skills} max={8} />
                          <span className="text-[11px] text-ink-3">{SOURCE_LABEL[j.source_kind] ?? j.source_kind}</span>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <Pagination page={d.page} pages={d.pages} total={d.total} onPage={setPage} />
                </>
              )}
            </Query>
          </Panel>
        </div>

        <aside className="space-y-6">
          <Panel title="In-demand skills" description="Click to filter">
            <div className="flex flex-wrap gap-1">
              {(fc?.skills ?? []).slice(0, 24).map((s: any) => (
                <button key={s.name} onClick={() => !f.skill.includes(s.name) && set("skill", [...f.skill, s.name])} className="rounded border border-line bg-surface-2 px-1.5 py-0.5 text-xs text-ink-2 hover:border-accent hover:text-accent">
                  {s.name} <span className="num text-ink-3">{s.count}</span>
                </button>
              ))}
            </div>
          </Panel>
          <Panel title="Hiring now" description="Companies with the most new openings this week" flush>
            <Query q={radar} empty={(d) => !d.length && <p className="p-4 text-sm text-ink-3">No recent hiring activity.</p>}>
              {(d) => (
                <ul>
                  {d.slice(0, 10).map((c) => (
                    <li key={c.company} className="flex items-center justify-between border-b border-line px-4 py-2 text-sm last:border-0">
                      <button className="truncate text-left text-ink hover:text-accent" onClick={() => set("q", c.company)}>{c.company}</button>
                      <span className="num shrink-0 text-xs text-ink-3" title={`latest ${timeAgo(c.latest)}`}>{c.new_openings} new{c.entry_level_openings ? ` · ${c.entry_level_openings} entry` : ""}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Query>
          </Panel>
          <Panel title="Where these jobs come from">
            <ul className="space-y-1 text-xs text-ink-3">
              {Object.entries(fc?.source_kind ?? {}).map(([k, n]) => <li key={k} className="flex justify-between"><span>{SOURCE_LABEL[k] ?? k}</span><span className="num">{String(n)}</span></li>)}
            </ul>
            <p className="mt-3 text-xs text-ink-3">Only official public job-board APIs and employer postings are used. No scraping of sites that prohibit it.</p>
          </Panel>
        </aside>
      </div>
    </>
  );
}
