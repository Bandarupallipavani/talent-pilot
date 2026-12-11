"use client";

import { Download } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { SL_ORDER, SL_SETTABLE } from "@/components/agency";
import { Button, Field, PageHeader, Query, Select } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const TONE: Record<string, string> = { placed: "border-t-ok", selected: "border-t-ok", rejected: "border-t-bad", withdrawn: "border-t-line-strong", consent_requested: "border-t-warn" };

export default function Pipeline() {
  const [rid, setRid] = useState("");
  const reqs = useApi<any[]>("/agency/requirements");
  const q = useApi<Record<string, any[]>>("/agency/pipeline", { requirement_id: rid || undefined });
  const move = useAction(({ id, status }: { id: string; status: string }) => api.patch(`/agency/shortlist/${id}`, { status }), {
    invalidate: ["/agency/pipeline", "/agency/dashboard"], success: "Moved.",
  });
  return (
    <>
      <PageHeader title="Pipeline" description="Eligible candidates across your requirements. Consent stages move on their own when students decide."
        actions={<Button icon={<Download className="size-4" />} onClick={() => api.download("/agency/pipeline-export", undefined, "pipeline.csv")}>Export CSV</Button>} />
      <div className="mb-3"><Field label="Requirement" className="w-80"><Select value={rid} onChange={(e) => setRid(e.target.value)} options={[{ value: "", label: "All requirements" }, ...(reqs.data ?? []).map((r) => ({ value: r.id, label: r.title }))]} /></Field></div>
      <Query q={q}>
        {(cols) => (
          <div className="-mx-4 overflow-x-auto px-4 pb-4 lg:-mx-6 lg:px-6">
            <div className="flex min-w-max gap-3">
              {SL_ORDER.map((s) => {
                const items = cols[s] ?? [];
                return (
                  <section key={s} className={`w-64 shrink-0 rounded-lg border border-t-2 border-line bg-surface-2/40 ${TONE[s] ?? "border-t-accent"}`} aria-label={humanize(s)}>
                    <header className="flex items-center justify-between px-3 py-2 text-xs font-medium text-ink-2"><span>{humanize(s)}</span><span className="num text-ink-3">{items.length}</span></header>
                    <ul className="space-y-2 px-2 pb-2">
                      {items.map((x) => (
                        <li key={x.id} className="rounded-md border border-line bg-surface p-2.5 text-sm shadow-panel">
                          <div className="flex items-start justify-between gap-2">
                            <Link href={`/agency/students/${x.student_id}`} className="font-medium text-ink hover:text-accent hover:underline">{x.student.full_name}</Link>
                            <span className="num text-xs font-semibold text-ink-2">{Math.round(x.score)}</span>
                          </div>
                          <Link href={`/agency/requirements/${x.requirement_id}`} className="block truncate text-xs text-ink-3 hover:text-ink">{x.requirement_title}</Link>
                          <Select aria-label={`Move ${x.student.full_name}`} className="mt-2 h-7 text-xs" value={SL_SETTABLE.includes(s) ? s : ""}
                            onChange={(e) => e.target.value && move.mutate({ id: x.id, status: e.target.value })}
                            options={[...(SL_SETTABLE.includes(s) ? [] : [{ value: "", label: "Move to…" }]), ...SL_SETTABLE.map((v) => ({ value: v, label: humanize(v) }))]} />
                        </li>
                      ))}
                      {!items.length && <li className="px-1 py-3 text-center text-xs text-ink-3">—</li>}
                    </ul>
                  </section>
                );
              })}
            </div>
          </div>
        )}
      </Query>
    </>
  );
}
