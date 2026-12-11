"use client";

import { Plus, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Field, Input, Modal, Notice, PageHeader, Panel, Query, Select, StatusBadge, Table, Td, Th, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const KINDS = [
  { value: "greenhouse", label: "Greenhouse board (official API)", hint: "Board token from boards.greenhouse.io/<token>" },
  { value: "lever", label: "Lever postings (official API)", hint: "Company slug from jobs.lever.co/<slug>" },
  { value: "remotive", label: "Remotive (public API)", hint: "Category slug, e.g. software-dev" },
  { value: "arbeitnow", label: "Arbeitnow (public API)", hint: "Any label, e.g. all" },
  { value: "linkedin", label: "LinkedIn (partner program only)", hint: "Requires LinkedIn partner API access" },
];
const EMPTY = { kind: "greenhouse", identifier: "", display_name: "", min_interval_minutes: "60" };

export default function AdminSources() {
  const q = useApi<any[]>("/admin/sources", undefined, { refetchInterval: 15000 } as any);
  const [form, setForm] = useState<typeof EMPTY | null>(null);
  const inv = ["/admin/sources"];
  const add = useAction(() => api.post("/admin/sources", { ...form, min_interval_minutes: Number(form!.min_interval_minutes) || 60 }), { invalidate: inv, success: "Source added — first sync is scheduled.", onSuccess: () => setForm(null) });
  const patch = useAction(({ id, body }: { id: string; body: any }) => api.patch(`/admin/sources/${id}`, body), { invalidate: inv, success: "Source updated." });
  const sync = useAction((id: string) => api.post(`/admin/sources/${id}/sync`), { invalidate: inv, success: (r: any) => (r.queued ? "Sync queued." : "A sync is already queued.") });
  const kind = KINDS.find((k) => k.value === form?.kind);
  return (
    <>
      <PageHeader title="Job sources" description="Only official or public APIs whose terms allow aggregation. No scraping, no bypassing site controls." actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Add source</Button>} />
      <Panel flush>
        <Query q={q}>
          {(d) => (
            <Table>
              <thead><tr><Th>Source</Th><Th className="text-right">Active jobs</Th><Th>Last run</Th><Th>Interval</Th><Th>Enabled</Th><Th /></tr></thead>
              <tbody>
                {d.map((s) => (
                  <tr key={s.id} className={s.enabled ? "" : "opacity-60"}>
                    <Td><div className="font-medium text-ink">{s.display_name}</div><div className="text-xs text-ink-3">{humanize(s.kind)} · {s.identifier}</div>{s.license_note && <div className="mt-0.5 max-w-md text-[11px] text-ink-3">{s.license_note}</div>}</Td>
                    <Td className="num text-right">{s.active_jobs.toLocaleString()}</Td>
                    <Td>
                      {s.last_run_at ? <><StatusBadge status={s.last_status ?? "unknown"} /><div className="text-xs text-ink-3" title={fmtDate(s.last_run_at, true)}>{timeAgo(s.last_run_at)}{s.last_stats?.fetched != null ? ` · ${s.last_stats.fetched} fetched` : ""}</div></> : <span className="text-ink-3">Never</span>}
                      {s.last_error && <div className="max-w-xs truncate text-xs text-bad" title={s.last_error}>{s.last_error}</div>}
                    </Td>
                    <Td>
                      <Select aria-label="Sync interval" className="h-7 w-28 text-xs" value={String(s.min_interval_minutes)} onChange={(e) => patch.mutate({ id: s.id, body: { min_interval_minutes: Number(e.target.value) } })}
                        options={[15, 30, 60, 180, 360, 720, 1440].map((m) => ({ value: String(m), label: m < 60 ? `${m} min` : `${m / 60} h` }))} />
                    </Td>
                    <Td><Toggle label={<span className="sr-only">Enabled</span>} checked={s.enabled} onChange={(v) => patch.mutate({ id: s.id, body: { enabled: v } })} /></Td>
                    <Td className="text-right"><Button size="sm" icon={<RefreshCw className="size-3.5" />} disabled={!s.enabled} loading={sync.isPending && sync.variables === s.id} onClick={() => sync.mutate(s.id)}>Sync now</Button></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={!!form} onClose={() => setForm(null)} title="Add a job source" footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.identifier || !form?.display_name} loading={add.isPending} onClick={() => add.mutate()}>Add</Button></>}>
        {form && (
          <div className="grid gap-3">
            <Field label="Type"><Select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })} options={KINDS.map(({ value, label }) => ({ value, label }))} /></Field>
            {form.kind === "linkedin" && <Notice tone="warn" title="LinkedIn requires partner API access">TalentPilot doesn&apos;t scrape LinkedIn. This source stays inactive until partner credentials are configured; see docs/INTEGRATIONS.md.</Notice>}
            <Field label="Identifier" hint={kind?.hint}><Input value={form.identifier} onChange={(e) => setForm({ ...form, identifier: e.target.value.trim() })} pattern="[A-Za-z0-9_\-]{2,100}" /></Field>
            <div className="grid grid-cols-[1fr_8rem] gap-3">
              <Field label="Display name"><Input value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} placeholder="Acme Corp" /></Field>
              <Field label="Sync every (min)"><Input type="number" min={15} value={form.min_interval_minutes} onChange={(e) => setForm({ ...form, min_interval_minutes: e.target.value })} /></Field>
            </div>
            {["greenhouse", "lever"].includes(form.kind) && <p className="text-xs text-ink-3">The board is checked before it&apos;s added; an unknown identifier is rejected.</p>}
            <Badge className="w-fit">Respects each provider&apos;s rate limits and terms</Badge>
          </div>
        )}
      </Modal>
    </>
  );
}
