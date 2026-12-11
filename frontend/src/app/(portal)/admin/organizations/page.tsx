"use client";

import { useState } from "react";
import { Badge, Button, Field, Modal, PageHeader, Pagination, Panel, Query, Select, Table, Td, Th } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

export default function AdminOrgs() {
  const { user } = useAuth();
  const [f, setF] = useState({ kind: "", page: 1 });
  const q = useApi<Paged<any>>("/admin/organizations", { kind: f.kind || undefined, page: f.page, size: 25 });
  const [confirm, setConfirm] = useState<{ o: any; body: any; label: string; detail: string } | null>(null);
  const patch = useAction(() => api.patch(`/admin/organizations/${confirm!.o.id}`, confirm!.body), { invalidate: ["/admin/organizations", "/admin/users"], success: "Organization updated.", onSuccess: () => setConfirm(null) });
  return (
    <>
      <PageHeader title="Organizations" description="Agencies, employers and students' personal workspaces." />
      <div className="mb-3"><Field label="Kind" className="w-44"><Select value={f.kind} onChange={(e) => setF({ kind: e.target.value, page: 1 })} options={["", "agency", "employer", "personal", "platform"]} /></Field></div>
      <Panel flush>
        <Query q={q}>
          {(d) => (
            <>
              <Table>
                <thead><tr><Th>Organization</Th><Th>Kind</Th><Th className="text-right">Members</Th><Th className="text-right">Students</Th><Th>Plan</Th><Th>Status</Th><Th /></tr></thead>
                <tbody>
                  {d.items.map((o) => (
                    <tr key={o.id} className={o.is_active ? "" : "opacity-60"}>
                      <Td><div className="font-medium text-ink">{o.name}</div><div className="text-xs text-ink-3">{o.website ?? o.slug} · {fmtDate(o.created_at)}</div></Td>
                      <Td>{humanize(o.kind)}{o.kind === "employer" && <div className="mt-0.5">{o.employer_verified ? <Badge tone="ok">Verified</Badge> : <Badge>Unverified</Badge>}</div>}</Td>
                      <Td className="num text-right">{o.members}</Td>
                      <Td className="num text-right">{o.managed_students ?? "—"}</Td>
                      <Td>{o.plan ?? "—"}</Td>
                      <Td>{o.is_active ? <Badge tone="ok">Active</Badge> : <Badge tone="bad">Suspended</Badge>}</Td>
                      <Td className="text-right whitespace-nowrap">
                        {o.kind === "employer" && <Button size="sm" variant="ghost" onClick={() => setConfirm({ o, body: { employer_verified: !o.employer_verified }, label: `${o.employer_verified ? "Remove verification from" : "Verify"} ${o.name}?`, detail: "Verified employers show a badge to agencies. Verify only after checking the company's identity." })}>{o.employer_verified ? "Unverify" : "Verify"}</Button>}
                        {o.id !== user?.org_id && <Button size="sm" variant="ghost" onClick={() => setConfirm({ o, body: { is_active: !o.is_active }, label: `${o.is_active ? "Suspend" : "Reactivate"} ${o.name}?`, detail: o.is_active ? "Every member is signed out and blocked until the organization is reactivated." : "Members can sign in again." })}>{o.is_active ? "Suspend" : "Reactivate"}</Button>}
                      </Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={(p) => setF({ ...f, page: p })} /></div>
            </>
          )}
        </Query>
      </Panel>
      <Modal open={!!confirm} onClose={() => setConfirm(null)} title={confirm?.label ?? ""} footer={<><Button onClick={() => setConfirm(null)}>Cancel</Button><Button variant={confirm?.body.is_active === false ? "danger" : "primary"} loading={patch.isPending} onClick={() => patch.mutate()}>Confirm</Button></>}>
        <p className="text-sm text-ink-2">{confirm?.detail}</p>
      </Modal>
    </>
  );
}
