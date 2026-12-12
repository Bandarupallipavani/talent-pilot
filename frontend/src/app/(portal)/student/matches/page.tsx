"use client";

import { Bookmark, EyeOff, GraduationCap, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { AcademicBadge, AcademicsModal } from "@/components/eligibility";
import { JobMeta, REC_LABEL } from "@/components/jobs";
import { Badge, Button, Checkbox, EmptyState, Input, PageHeader, Pagination, Panel, Query, ScoreLegend, ScoreMeter, Select, StatusBadge } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

export default function MatchesPage() {
  const [acadOpen, setAcadOpen] = useState(false);
  const [f, setF] = useState({ q: "", min_score: "0", eligible_only: false, status: "", work_mode: "", employment_type: "", sort: "score" });
  const [page, setPage] = useState(1);
  const params = { ...f, eligible_only: f.eligible_only || undefined, page, size: 20 };
  const matches = useApi<Paged<any>>("/student/matches", params, { placeholderData: (p: any) => p } as any);
  const setStatus = useAction(({ id, status }: { id: string; status: string }) => api.patch(`/student/matches/${id}`, { status }), {
    invalidate: ["/student/matches", "/student/dashboard"],
  });
  const refresh = useAction(() => api.post("/student/matches/refresh"), {
    invalidate: ["/student/matches"],
    success: (r: any) => (r.queued ? "Re-matching queued — scores refresh in a moment." : "A re-match is already running."),
  });
  const upd = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    setPage(1);
    setF({ ...f, [k]: e.target.value });
  };

  return (
    <>
      <PageHeader
        title="Matched jobs"
        description="Every job is scored against your profile with the reasons shown. A mandatory gap means you don't meet an essential requirement — such roles are never marked eligible."
        actions={<>
          <Button icon={<GraduationCap className="size-4" />} onClick={() => setAcadOpen(true)}>Academic details</Button>
          <Button icon={<RefreshCw className="size-4" />} loading={refresh.isPending} onClick={() => refresh.mutate()}>Re-match now</Button>
        </>}
      />
      <AcademicsModal open={acadOpen} onClose={() => setAcadOpen(false)} />
      <div className="mb-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-[1fr_repeat(5,auto)] lg:items-center">
        <Input placeholder="Search title or company" value={f.q} onChange={upd("q")} aria-label="Search matches" />
        <Select aria-label="Minimum score" value={f.min_score} onChange={upd("min_score")} options={[{ value: "0", label: "Any score" }, { value: "50", label: "50+" }, { value: "65", label: "65+" }, { value: "80", label: "80+" }]} />
        <Select aria-label="Work mode" value={f.work_mode} onChange={upd("work_mode")} options={[{ value: "", label: "Any work mode" }, "remote", "hybrid", "onsite"]} />
        <Select aria-label="Employment type" value={f.employment_type} onChange={upd("employment_type")} options={[{ value: "", label: "Any type" }, "full_time", "internship", "contract", "part_time"]} />
        <Select aria-label="Show" value={f.status} onChange={upd("status")} options={[{ value: "", label: "New & saved" }, { value: "saved", label: "Saved only" }, { value: "dismissed", label: "Dismissed" }]} />
        <Select aria-label="Sort" value={f.sort} onChange={upd("sort")} options={[{ value: "score", label: "Best match" }, { value: "recent", label: "Most recent" }]} />
      </div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <Checkbox label="Only roles where I meet every mandatory requirement" checked={f.eligible_only} onChange={(v) => { setPage(1); setF({ ...f, eligible_only: v }); }} />
        <ScoreLegend />
      </div>
      <Panel flush>
        <Query q={matches} empty={(d) => !d.items.length && <EmptyState title="No matches for these filters">Loosen the filters, or update your target titles and locations in Profile & preferences.</EmptyState>}>
          {(d) => (
            <>
              <ul>
                {d.items.map((m) => (
                  <li key={m.id} className="grid gap-3 border-b border-line px-4 py-3 last:border-0 md:grid-cols-[1fr_15rem_auto] md:items-center">
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link href={`/student/jobs/${m.job.id}`} className="font-medium text-ink hover:text-accent hover:underline">{m.job.title}</Link>
                        <StatusBadge status={m.recommendation} label={REC_LABEL[m.recommendation]} />
                        {!m.eligible && <Badge tone="bad">Mandatory gap</Badge>}
                        {m.academic?.status !== "not_eligible" && <AcademicBadge a={m.academic} />}
                        {m.status === "saved" && <Badge tone="accent">Saved</Badge>}
                      </div>
                      <div className="mt-1"><JobMeta job={m.job} /></div>
                      <p className="mt-1.5 line-clamp-1 text-xs text-ink-3">
                        {m.mandatory_gaps?.[0] ?? (m.missing_required?.length ? `Missing: ${m.missing_required.slice(0, 5).join(", ")}` : m.explanation?.[0])}
                      </p>
                    </div>
                    <ScoreMeter m={m} compact />
                    <div className="flex gap-1 md:flex-col">
                      {m.status === "saved" ? (
                        <Button size="sm" variant="ghost" onClick={() => setStatus.mutate({ id: m.id, status: "new" })}>Unsave</Button>
                      ) : (
                        <Button size="sm" variant="ghost" icon={<Bookmark className="size-3.5" />} onClick={() => setStatus.mutate({ id: m.id, status: "saved" })}>Save</Button>
                      )}
                      {m.status === "dismissed" ? (
                        <Button size="sm" variant="ghost" onClick={() => setStatus.mutate({ id: m.id, status: "new" })}>Restore</Button>
                      ) : (
                        <Button size="sm" variant="ghost" icon={<EyeOff className="size-3.5" />} onClick={() => setStatus.mutate({ id: m.id, status: "dismissed" })}>Hide</Button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
              <Pagination page={d.page} pages={d.pages} total={d.total} onPage={setPage} />
            </>
          )}
        </Query>
      </Panel>
    </>
  );
}
