"use client";

import { ChevronDown, TrendingUp } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { CONF, DebriefBody } from "@/components/insights";
import { Badge, EmptyState, Notice, PageHeader, Panel, Query } from "@/components/ui";
import { fmtDate } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function DebriefsPage() {
  const q = useApi<any>("/student/debriefs");
  const [open, setOpen] = useState<string | null>(null);
  return (
    <>
      <PageHeader
        title="Rejection debriefs"
        description="When an application is turned down, TalentPilot works out the most likely reasons from your match, resume and progress, and what to change for the next one."
      />
      <Query q={q} empty={(d) => !d.items.length && <EmptyState title="No rejections yet">When an application is marked rejected (by you, or from a recruiter email in your inbox), its debrief appears here.</EmptyState>}>
        {(d) => (
          <div className="space-y-6">
            {d.patterns.length > 0 && (
              <Notice tone="info" title={<span className="inline-flex items-center gap-2"><TrendingUp className="size-4" />Patterns across your rejections</span>}>
                <ul className="list-disc space-y-0.5 pl-4">{d.patterns.map((p: string) => <li key={p}>{p}</li>)}</ul>
              </Notice>
            )}
            <Panel flush>
              <ul>
                {d.items.map((x: any) => {
                  const top = x.reasons[0];
                  const isOpen = open === x.id;
                  return (
                    <li key={x.id} className="border-b border-line last:border-0">
                      <button type="button" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : x.id)} className="flex w-full items-start gap-3 px-4 py-3 text-left hover:bg-surface-2/50">
                        <div className="min-w-0 flex-1">
                          <div className="font-medium text-ink">{x.job?.title} <span className="font-normal text-ink-3">at {x.job?.company_name}</span></div>
                          <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-ink-3">
                            <span>{x.stage_label}</span><span>·</span><span>{fmtDate(x.created_at)}</span>
                            {top && <Badge tone={CONF[top.confidence as keyof typeof CONF]?.tone ?? "neutral"}>{top.title}</Badge>}
                          </div>
                        </div>
                        <ChevronDown className={`mt-1 size-4 shrink-0 text-ink-3 transition ${isOpen ? "rotate-180" : ""}`} />
                      </button>
                      {isOpen && (
                        <div className="space-y-3 px-4 pb-4">
                          <DebriefBody d={x} />
                          <Link href={`/student/applications/${x.application_id}#debrief`} className="text-sm text-accent hover:underline">Add what the employer said →</Link>
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            </Panel>
            <p className="text-xs text-ink-3">{d.disclaimer}</p>
          </div>
        )}
      </Query>
    </>
  );
}
