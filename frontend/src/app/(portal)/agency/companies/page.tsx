"use client";

import { Plus } from "lucide-react";
import { useState } from "react";
import { Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, Table, Td, Textarea, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY = { name: "", domain: "", careers_url: "", industry: "", company_type: "unknown", location: "", notes: "" };
type C = typeof EMPTY & { id?: string };

export default function Companies() {
  const [search, setSearch] = useState("");
  const q = useApi<any[]>("/agency/companies", { q: search || undefined });
  const [form, setForm] = useState<C | null>(null);
  const [del, setDel] = useState<any>(null);
  const inv = ["/agency/companies"];
  const save = useAction(() => {
    const b = Object.fromEntries(Object.entries(form!).filter(([k]) => k !== "id").map(([k, v]) => [k, v === "" && k !== "name" ? null : v]));
    return form!.id ? api.patch(`/agency/companies/${form!.id}`, b) : api.post("/agency/companies", b);
  }, { invalidate: inv, success: "Company saved.", onSuccess: () => setForm(null) });
  const remove = useAction(() => api.del(`/agency/companies/${del.id}`), { invalidate: inv, success: "Company deleted.", onSuccess: () => setDel(null) });
  const ev = (k: keyof C) => (e: { target: { value: string } }) => setForm({ ...form!, [k]: e.target.value });

  return (
    <>
      <PageHeader title="Companies" description="Employers you work with. Used on requirements and HR contacts." actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>Add company</Button>} />
      <div className="mb-3"><Field label="Search" className="w-64"><Input value={search} onChange={(e) => setSearch(e.target.value)} /></Field></div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No companies yet" action={<Button variant="primary" onClick={() => setForm({ ...EMPTY })}>Add company</Button>} />}>
          {(d) => (
            <Table>
              <thead><tr><Th>Company</Th><Th>Type</Th><Th>Industry</Th><Th>Location</Th><Th /></tr></thead>
              <tbody>
                {d.map((c) => (
                  <tr key={c.id}>
                    <Td><div className="font-medium text-ink">{c.name}</div><div className="text-xs text-ink-3">{c.domain ?? ""}{c.careers_url && <> · <a href={c.careers_url} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">careers</a></>}</div></Td>
                    <Td>{humanize(c.company_type)}</Td>
                    <Td>{c.industry ?? "—"}</Td>
                    <Td>{c.location ?? "—"}</Td>
                    <Td className="text-right whitespace-nowrap">
                      <Button size="sm" variant="ghost" onClick={() => setForm({ ...EMPTY, ...Object.fromEntries(Object.entries(c).map(([k, v]) => [k, v ?? ""])), id: c.id } as C)}>Edit</Button>
                      <Button size="sm" variant="ghost" onClick={() => setDel(c)}>Delete</Button>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={!!form} onClose={() => setForm(null)} title={form?.id ? "Edit company" : "Add company"} footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.name.trim()} loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
        {form && (
          <div className="grid gap-3">
            <Field label="Name"><Input value={form.name} onChange={ev("name")} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Website domain"><Input value={form.domain} onChange={ev("domain")} placeholder="example.com" /></Field>
              <Field label="Type"><Select value={form.company_type} onChange={ev("company_type")} options={[{ value: "unknown", label: "Unknown" }, { value: "startup", label: "Startup" }, { value: "sme", label: "SME" }, { value: "mnc", label: "MNC" }]} /></Field>
              <Field label="Industry"><Input value={form.industry} onChange={ev("industry")} /></Field>
              <Field label="Location"><Input value={form.location} onChange={ev("location")} /></Field>
            </div>
            <Field label="Careers page URL"><Input type="url" value={form.careers_url} onChange={ev("careers_url")} /></Field>
            <Field label="Notes"><Textarea value={form.notes} onChange={ev("notes")} /></Field>
          </div>
        )}
      </Modal>
      <Modal open={!!del} onClose={() => setDel(null)} title={`Delete ${del?.name ?? ""}?`} footer={<><Button onClick={() => setDel(null)}>Cancel</Button><Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()}>Delete</Button></>}>
        <p className="text-sm text-ink-2">Requirements and contacts linked to this company keep their data but lose the link.</p>
      </Modal>
    </>
  );
}
