"use client";

import { useState } from "react";
import { Badge, Button, EmptyState, Field, Input, Modal, PageHeader, Pagination, Panel, Query, Select, Table, Td, Th } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const ORG_ROLES = ["agency_admin", "recruiter", "employer", "super_admin"];

export default function AdminUsers() {
  const { user: me } = useAuth();
  const [f, setF] = useState({ q: "", role: "", page: 1 });
  const q = useApi<Paged<any>>("/admin/users", { q: f.q || undefined, role: f.role || undefined, page: f.page, size: 25 });
  const [confirm, setConfirm] = useState<{ u: any; body: any; label: string } | null>(null);
  const patch = useAction(() => api.patch(`/admin/users/${confirm!.u.id}`, confirm!.body), { invalidate: ["/admin/users"], success: "User updated.", onSuccess: () => setConfirm(null) });
  return (
    <>
      <PageHeader title="Users" description="Deactivating a user signs them out everywhere immediately." />
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <Field label="Search" className="w-64"><Input value={f.q} onChange={(e) => setF({ ...f, q: e.target.value, page: 1 })} placeholder="Name or email" /></Field>
        <Field label="Role" className="w-44"><Select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value, page: 1 })} options={["", "student", ...ORG_ROLES]} /></Field>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.items.length && <EmptyState title="No users match" />}>
          {(d) => (
            <>
              <Table>
                <thead><tr><Th>User</Th><Th>Role</Th><Th>Organization</Th><Th>Last login</Th><Th>Status</Th><Th /></tr></thead>
                <tbody>
                  {d.items.map((u) => (
                    <tr key={u.id} className={u.is_active ? "" : "opacity-60"}>
                      <Td><div className="font-medium text-ink">{u.full_name}</div><div className="text-xs text-ink-3">{u.email} · joined {fmtDate(u.created_at)}</div></Td>
                      <Td>
                        {u.role === "student" ? humanize(u.role) : (
                          <Select aria-label="Role" className="h-7 w-36 text-xs" value={u.role} disabled={u.id === me?.id}
                            onChange={(e) => setConfirm({ u, body: { role: e.target.value }, label: `Change ${u.full_name}'s role to ${humanize(e.target.value)}?` })} options={ORG_ROLES} />
                        )}
                      </Td>
                      <Td className="text-ink-2">{u.org_name ?? "—"}</Td>
                      <Td className="text-ink-3">{u.last_login_at ? timeAgo(u.last_login_at) : "Never"}{u.failed_logins > 0 && <div className="text-xs text-warn">{u.failed_logins} failed attempts</div>}</Td>
                      <Td>{!u.is_active ? <Badge tone="bad">Deactivated</Badge> : u.locked_until && new Date(u.locked_until) > new Date() ? <Badge tone="warn">Locked</Badge> : <Badge tone="ok">Active</Badge>}</Td>
                      <Td className="text-right">{u.id !== me?.id && <Button size="sm" variant={u.is_active ? "ghost" : "secondary"} onClick={() => setConfirm({ u, body: { is_active: !u.is_active }, label: `${u.is_active ? "Deactivate" : "Reactivate"} ${u.full_name}?` })}>{u.is_active ? "Deactivate" : "Reactivate"}</Button>}</Td>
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
        <p className="text-sm text-ink-2">{confirm?.body.is_active === false ? "They'll be signed out and unable to log in until reactivated." : "This is recorded in the audit log."}</p>
      </Modal>
    </>
  );
}
