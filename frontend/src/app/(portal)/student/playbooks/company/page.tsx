"use client";

import { ArrowLeft, Plus, Target } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { Badge, Button, EmptyState, KV, PageHeader, Panel, Query } from "@/components/ui";
import { useApi } from "@/lib/hooks";

function Bar({ pct }: { pct: number }) {
  return <div className="h-1.5 w-full overflow-hidden rounded-full bg-surface-2"><div className="h-full bg-accent" style={{ width: `${Math.max(4, pct)}%` }} /></div>;
}

function Playbook() {
  const name = useSearchParams().get("name") ?? "";
  const q = useApi<any>(name ? "/playbooks/company" : null, { name });
  return (
    <>
      <Link href="/student/playbooks" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Playbooks</Link>
      <Query q={q}>
        {(p) => {
          const share = `/student/playbooks/share?company=${encodeURIComponent(p.company)}`;
          const practise = p.my_jobs?.[0] ? `/student/interview-prep?job=${p.my_jobs[0].id}` : null;
          return (
            <>
              <PageHeader
                title={`${p.company}: interview playbook`}
                description={p.report_count ? `From ${p.report_count} interview${p.report_count === 1 ? "" : "s"} shared by students${p.latest_month ? `, most recently ${p.latest_month}` : ""}.` : "No one has shared an interview here yet."}
                actions={<>
                  {practise && <Link href={practise}><Button variant="primary" icon={<Target className="size-4" />}>Practise for {p.my_jobs[0].title}</Button></Link>}
                  <Link href={share}><Button icon={<Plus className="size-4" />}>Share your interview</Button></Link>
                </>}
              />
              {!p.report_count ? (
                <div className="space-y-6">
                  <Panel><EmptyState title="Be the first to share" action={<Link href={share}><Button variant="primary">Share an interview</Button></Link>}>Interviewed here? Two minutes of your rounds and questions helps everyone who applies after you.</EmptyState></Panel>
                  {p.job_skills?.length > 0 && <SkillDemand p={p} />}
                </div>
              ) : (
                <div className="grid gap-6 lg:grid-cols-[1fr_20rem]">
                  <div className="min-w-0 space-y-6">
                    <Panel title="The usual process" description={p.typical_round_count ? `Most candidates went through ${p.typical_round_count} round${p.typical_round_count === 1 ? "" : "s"}` : undefined}>
                      <ol className="flex flex-wrap items-center gap-2">
                        {p.typical_rounds.map((r: any, i: number) => (
                          <li key={r.kind} className="flex items-center gap-2">
                            {i > 0 && <span className="text-ink-3">→</span>}
                            <span className="rounded-md border border-line px-3 py-1.5 text-sm"><span className="font-medium text-ink">{r.label}</span> <span className="text-xs text-ink-3">{r.share}%</span></span>
                          </li>
                        ))}
                      </ol>
                      <p className="mt-2 text-xs text-ink-3">The percentage is how many reports included that round.</p>
                    </Panel>
                    <Panel title="Topics asked most">
                      <ul className="space-y-2.5">
                        {p.topics.map((t: any) => (
                          <li key={t.topic} className="grid grid-cols-[minmax(0,10rem)_1fr_auto] items-center gap-3 text-sm">
                            <span className="truncate text-ink" title={t.topic}>{t.topic}</span>
                            <Bar pct={t.share} />
                            <span className="num w-24 text-right text-xs text-ink-3">{t.count} report{t.count === 1 ? "" : "s"}</span>
                          </li>
                        ))}
                      </ul>
                    </Panel>
                    <Panel title="Questions students remember" flush>
                      <ul>
                        {p.questions.map((x: any, i: number) => (
                          <li key={i} className="flex items-start justify-between gap-3 border-b border-line px-4 py-3 text-sm last:border-0">
                            <div><p className="text-ink">{x.question}</p><div className="mt-0.5 text-xs text-ink-3">{x.round_label}{x.role ? ` · ${x.role}` : ""}</div></div>
                            {x.count > 1 && <Badge tone="accent">Asked {x.count}×</Badge>}
                          </li>
                        ))}
                      </ul>
                    </Panel>
                    {p.tips?.length > 0 && (
                      <Panel title="Tips">
                        <ul className="space-y-3">{p.tips.map((t: string, i: number) => <li key={i} className="whitespace-pre-line border-l-2 border-line pl-3 text-sm text-ink-2">{t}</li>)}</ul>
                      </Panel>
                    )}
                  </div>
                  <div className="space-y-6">
                    <Panel title="At a glance">
                      <KV rows={[
                        ["Difficulty", `${p.difficulty} / 5`],
                        ["Round length", p.avg_round_minutes ? `~${p.avg_round_minutes} min` : "—"],
                        ["Roles", p.roles.map((r: any) => r.role).join(", ")],
                        ["Outcomes", p.outcomes ? Object.entries(p.outcomes).map(([k, v]) => `${v} ${k}`).join(", ") : `Shown once ${p.min_contributors} students contribute`],
                      ]} />
                    </Panel>
                    {p.job_skills?.length > 0 && <SkillDemand p={p} />}
                    {p.my_jobs?.length > 0 && (
                      <Panel title="Your jobs here">
                        <ul className="space-y-2 text-sm">
                          {p.my_jobs.map((j: any) => (
                            <li key={j.id} className="flex items-center justify-between gap-2">
                              <Link href={`/student/jobs/${j.id}`} className="truncate text-ink hover:text-accent hover:underline">{j.title}</Link>
                              <Link href={`/student/interview-prep?job=${j.id}`} className="shrink-0 text-xs text-accent hover:underline">Practise</Link>
                            </li>
                          ))}
                        </ul>
                        <p className="mt-2 text-xs text-ink-3">Practice for these jobs also covers the topics above.</p>
                      </Panel>
                    )}
                  </div>
                </div>
              )}
              <p className="mt-6 text-xs text-ink-3">Shared by students, not by the company. Processes change, so treat this as a guide.</p>
            </>
          );
        }}
      </Query>
    </>
  );
}

function SkillDemand({ p }: { p: any }) {
  return (
    <Panel title="What their job postings ask for" description="Required skills in the company's active postings">
      <ul className="space-y-1.5 text-sm">
        {p.job_skills.map((s: any) => <li key={s.skill} className="flex justify-between gap-2"><span className="text-ink">{s.skill}</span><span className="num text-xs text-ink-3">{s.jobs} of {s.of}</span></li>)}
      </ul>
    </Panel>
  );
}

export default function PlaybookPage() {
  return <Suspense><Playbook /></Suspense>;
}
