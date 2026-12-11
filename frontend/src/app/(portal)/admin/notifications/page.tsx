"use client";

import { Send } from "lucide-react";
import { useState } from "react";
import { Button, Field, Input, Modal, PageHeader, Panel, Query, Select, Table, Td, Textarea, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

export default function AdminBroadcast() {
  const stats = useApi<any[]>("/admin/notifications/stats");
  const [f, setF] = useState({ title: "", body: "", role: "", priority: "normal" });
  const [confirm, setConfirm] = useState(false);
  const send = useAction(() => api.post("/admin/broadcast", { ...f, role: f.role || null }), {
    invalidate: ["/admin/notifications/stats"], success: (r: any) => `Sent to ${r.sent} user${r.sent === 1 ? "" : "s"}.`,
    onSuccess: () => { setConfirm(false); setF({ title: "", body: "", role: "", priority: "normal" }); },
  });
  return (
    <>
      <PageHeader title="Broadcast" description="In-app announcements to every active user, or to one role." />
      <div className="grid gap-6 lg:grid-cols-[1fr_24rem]">
        <Panel title="New announcement">
          <div className="grid gap-3">
            <Field label="Title"><Input maxLength={300} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></Field>
            <Field label="Message"><Textarea className="min-h-32" maxLength={5000} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Audience"><Select value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })} options={[{ value: "", label: "Everyone" }, { value: "student", label: "Students" }, { value: "agency_admin", label: "Agency admins" }, { value: "recruiter", label: "Recruiters" }, { value: "employer", label: "Employers" }]} /></Field>
              <Field label="Priority"><Select value={f.priority} onChange={(e) => setF({ ...f, priority: e.target.value })} options={["low", "normal", "high"]} /></Field>
            </div>
            <div><Button variant="primary" icon={<Send className="size-4" />} disabled={!f.title.trim() || !f.body.trim()} onClick={() => setConfirm(true)}>Send…</Button></div>
          </div>
        </Panel>
        <Panel title="Delivery, last 7 days" flush>
          <Query q={stats} empty={(d) => !d.length && <p className="px-4 py-4 text-sm text-ink-3">No notifications in the last week.</p>}>
            {(d) => (
              <Table>
                <thead><tr><Th>Kind</Th><Th className="text-right">Sent</Th><Th className="text-right">Read</Th><Th className="text-right">Emailed</Th></tr></thead>
                <tbody>{d.map((s) => <tr key={s.kind}><Td>{humanize(s.kind)}</Td><Td className="num text-right">{s.sent}</Td><Td className="num text-right">{s.read_rate}%</Td><Td className="num text-right">{s.emailed}</Td></tr>)}</tbody>
              </Table>
            )}
          </Query>
        </Panel>
      </div>
      <Modal open={confirm} onClose={() => setConfirm(false)} title="Send this announcement?" footer={<><Button onClick={() => setConfirm(false)}>Cancel</Button><Button variant="primary" loading={send.isPending} onClick={() => send.mutate()}>Send now</Button></>}>
        <p className="text-sm text-ink-2">“{f.title}” goes to {f.role ? `every active ${humanize(f.role).toLowerCase()}` : "every active user"}. It can&apos;t be recalled.</p>
      </Modal>
    </>
  );
}
