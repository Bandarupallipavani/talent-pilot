"use client";

import { UserPlus } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Field, Input, Modal, Notice, PageHeader, Panel, Query, Select, Table, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY = { email: "", full_name: "", role: "recruiter", title: "" };

export default function Team() {
  const { user } = useAuth();
  const isAdmin = user?.role === "agency_admin";
  const q = useApi<any[]>("/agency/team");
  const [form, setForm] = useState<typeof EMPTY | null>(null);
  const [res, setRes] = useState<any>(null);
  const [rm, setRm] = useState<any>(null);
  const invite = useAction(() => api.post("/agency/team", { ...form, title: form!.title || null }), { invalidate: ["/agency/team"], onSuccess: (r: any) => { setForm(null); setRes(r); } });
  const remove = useAction(() => api.del(`/agency/team/${rm.user_id}`), { invalidate: ["/agency/team"], success: "Access removed and sessions signed out.", onSuccess: () => setRm(null) });
  return (
    <>
      <PageHeader title="Team" description="Admins manage billing and team; recruiters work students and requirements." actions={isAdmin && <Button variant="primary" icon={<UserPlus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Invite member</Button>} />
      {res && (
        <div className="mb-4">
          {res.invite_email === "sent" ? <Notice tone="ok" title="Invitation emailed" /> : (
            <Notice tone="warn" title="Member added, but the invitation email wasn't sent" actions={<Button size="sm" onClick={() => navigator.clipboard.writeText(res.invite_link)}>Copy link</Button>}>
              Outbound email isn&apos;t configured. Share this one-time link (valid 7 days): <span className="num break-all text-xs">{res.invite_link}</span>
            </Notice>
          )}
        </div>
      )}
      <Panel flush>
        <Query q={q}>
          {(d) => (
            <Table>
              <thead><tr><Th>Member</Th><Th>Role</Th><Th>Status</Th><Th>Joined</Th><Th /></tr></thead>
              <tbody>
                {d.map((m) => (
                  <tr key={m.id} className={m.active ? "" : "opacity-60"}>
                    <Td><div className="font-medium text-ink">{m.full_name}{m.user_id === user?.id && <span className="text-ink-3"> (you)</span>}</div><div className="text-xs text-ink-3">{m.email}{m.title ? ` · ${m.title}` : ""}</div></Td>
                    <Td>{humanize(m.role === "agency_admin" ? "admin" : m.role)}</Td>
                    <Td>{!m.active ? <Badge>Removed</Badge> : m.invited ? <Badge tone="warn">Invited</Badge> : <Badge tone="ok">Active</Badge>}</Td>
                    <Td className="text-ink-3">{fmtDate(m.created_at)}</Td>
                    <Td className="text-right">{isAdmin && m.active && m.user_id !== user?.id && <Button size="sm" variant="ghost" onClick={() => setRm(m)}>Remove</Button>}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={!!form} onClose={() => setForm(null)} title="Invite a team member" footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.email.includes("@") || !form?.full_name.trim()} loading={invite.isPending} onClick={() => invite.mutate()}>Invite</Button></>}>
        {form && (
          <div className="grid gap-3">
            <Field label="Full name"><Input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field>
            <Field label="Email"><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Role"><Select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} options={[{ value: "recruiter", label: "Recruiter" }, { value: "agency_admin", label: "Admin" }]} /></Field>
              <Field label="Title (optional)"><Input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></Field>
            </div>
          </div>
        )}
      </Modal>
      <Modal open={!!rm} onClose={() => setRm(null)} title={`Remove ${rm?.full_name ?? ""}?`} footer={<><Button onClick={() => setRm(null)}>Cancel</Button><Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()}>Remove access</Button></>}>
        <p className="text-sm text-ink-2">They&apos;re signed out everywhere and can no longer access your agency. Their past actions stay in the audit log.</p>
      </Modal>
    </>
  );
}
