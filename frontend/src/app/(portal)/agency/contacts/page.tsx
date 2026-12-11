"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, StatusBadge, Table, Td, Textarea, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY = { name: "", email: "", phone: "", title: "", company_id: "", linkedin_url: "", notes: "", status: "active" };
type C = typeof EMPTY & { id?: string };

function History({ id, onClose }: { id: string; onClose: () => void }) {
  const q = useApi<any>(`/agency/contacts/${id}/history`);
  return (
    <Modal open onClose={onClose} wide title={q.data ? `History — ${q.data.contact.name}` : "History"}>
      <Query q={q}>
        {(h) => {
          const items = [
            ...h.sent.map((x: any) => ({ at: x.sent_at ?? x.created_at, dir: "out", subject: x.subject, status: x.status })),
            ...h.received.map((x: any) => ({ at: x.received_at, dir: "in", subject: x.subject, status: x.category })),
          ].sort((a, b) => b.at.localeCompare(a.at));
          return (
            <div className="space-y-4 text-sm">
              {h.requirements.length > 0 && <div><div className="mb-1 text-xs text-ink-3">Requirements</div><ul className="space-y-1">{h.requirements.map((r: any) => <li key={r.id}><Link href={`/agency/requirements/${r.id}`} className="text-accent hover:underline">{r.title}</Link> <span className="text-xs text-ink-3">· {humanize(r.status)}</span></li>)}</ul></div>}
              <div>
                <div className="mb-1 text-xs text-ink-3">Emails</div>
                {items.length ? <ul className="divide-y divide-line">{items.map((x, i) => <li key={i} className="flex items-center justify-between gap-2 py-1.5"><span className="min-w-0 truncate"><span className={`mr-2 text-xs ${x.dir === "out" ? "text-accent" : "text-info"}`}>{x.dir === "out" ? "Sent" : "Received"}</span>{x.subject}</span><span className="shrink-0 text-xs text-ink-3">{humanize(x.status)} · {fmtDate(x.at)}</span></li>)}</ul> : <p className="text-ink-3">No emails yet.</p>}
              </div>
            </div>
          );
        }}
      </Query>
    </Modal>
  );
}

export default function Contacts() {
  const [f, setF] = useState({ q: "", company_id: "" });
  const q = useApi<any[]>("/agency/contacts", { q: f.q || undefined, company_id: f.company_id || undefined });
  const companies = useApi<any[]>("/agency/companies");
  const [form, setForm] = useState<C | null>(null);
  const [del, setDel] = useState<any>(null);
  const [hist, setHist] = useState<string | null>(null);
  const inv = ["/agency/contacts"];
  const save = useAction(() => {
    const b = Object.fromEntries(Object.entries(form!).filter(([k]) => k !== "id").map(([k, v]) => [k, v === "" && !["name", "email"].includes(k) ? null : v]));
    return form!.id ? api.patch(`/agency/contacts/${form!.id}`, b) : api.post("/agency/contacts", b);
  }, { invalidate: inv, success: "Contact saved.", onSuccess: () => setForm(null) });
  const remove = useAction(() => api.del(`/agency/contacts/${del.id}`), { invalidate: inv, success: "Contact deleted.", onSuccess: () => setDel(null) });
  const ev = (k: keyof C) => (e: { target: { value: string } }) => setForm({ ...form!, [k]: e.target.value });
  const compOpts = [{ value: "", label: "—" }, ...(companies.data ?? []).map((c) => ({ value: c.id, label: c.name }))];

  return (
    <>
      <PageHeader title="HR contacts" description="People you email about requirements. Contacts marked “do not contact” are never emailed by agents." actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Add contact</Button>} />
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <Field label="Search" className="w-64"><Input value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="Name or email" /></Field>
        <Field label="Company" className="w-56"><Select value={f.company_id} onChange={(e) => setF({ ...f, company_id: e.target.value })} options={[{ value: "", label: "All companies" }, ...compOpts.slice(1)]} /></Field>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No contacts" action={<Button variant="primary" onClick={() => setForm({ ...EMPTY })}>Add contact</Button>}>Contacts are also linked automatically when HR emails arrive in a connected inbox.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>Name</Th><Th>Company</Th><Th>Last contacted</Th><Th>Status</Th><Th /></tr></thead>
              <tbody>
                {d.map((c) => (
                  <tr key={c.id}>
                    <Td><div className="font-medium text-ink">{c.name}</div><div className="text-xs text-ink-3">{c.email}{c.title ? ` · ${c.title}` : ""}</div></Td>
                    <Td>{c.company_name ?? "—"}</Td>
                    <Td className="text-ink-3">{c.last_contacted_at ? timeAgo(c.last_contacted_at) : "Never"}</Td>
                    <Td><StatusBadge status={c.status} /></Td>
                    <Td className="text-right whitespace-nowrap">
                      <Button size="sm" variant="ghost" onClick={() => setHist(c.id)}>History</Button>
                      <Button size="sm" variant="ghost" onClick={() => setForm({ ...EMPTY, ...Object.fromEntries(Object.entries(c).filter(([k]) => k in EMPTY).map(([k, v]) => [k, v ?? ""])), id: c.id } as C)}>Edit</Button>
                      <Button size="sm" variant="ghost" onClick={() => setDel(c)}>Delete</Button>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      {hist && <History id={hist} onClose={() => setHist(null)} />}
      <Modal open={!!form} onClose={() => setForm(null)} title={form?.id ? "Edit contact" : "Add contact"} footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.name.trim() || !form?.email.includes("@")} loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
        {form && (
          <div className="grid gap-3">
            <div className="grid grid-cols-2 gap-3">
              <Field label="Name"><Input value={form.name} onChange={ev("name")} /></Field>
              <Field label="Email"><Input type="email" value={form.email} onChange={ev("email")} /></Field>
              <Field label="Job title"><Input value={form.title} onChange={ev("title")} /></Field>
              <Field label="Phone"><Input value={form.phone} onChange={ev("phone")} /></Field>
              <Field label="Company"><Select value={form.company_id} onChange={ev("company_id")} options={compOpts} /></Field>
              <Field label="Status"><Select value={form.status} onChange={ev("status")} options={["active", "inactive", "do_not_contact"]} /></Field>
            </div>
            <Field label="LinkedIn URL"><Input type="url" value={form.linkedin_url} onChange={ev("linkedin_url")} /></Field>
            <Field label="Notes"><Textarea value={form.notes} onChange={ev("notes")} /></Field>
          </div>
        )}
      </Modal>
      <Modal open={!!del} onClose={() => setDel(null)} title={`Delete ${del?.name ?? ""}?`} footer={<><Button onClick={() => setDel(null)}>Cancel</Button><Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()}>Delete</Button></>}>
        <p className="text-sm text-ink-2">Email history stays, but it will no longer be linked to this contact.</p>
      </Modal>
    </>
  );
}
