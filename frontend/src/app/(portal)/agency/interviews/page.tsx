"use client";

import { useState } from "react";
import { Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, StatusBadge, Table, Td, Textarea, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

function toLocal(iso: string) {
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export default function AgencyInterviews() {
  const q = useApi<any[]>("/agency/interviews");
  const [edit, setEdit] = useState<any>(null);
  const save = useAction(() => {
    const orig = q.data!.find((x) => x.id === edit.id);
    const body: any = { status: edit.status, outcome: edit.outcome || null, notes: edit.notes || null, location: edit.location || null };
    if (edit.when !== toLocal(orig.scheduled_at)) body.scheduled_at = new Date(edit.when).toISOString();
    return api.patch(`/agency/interviews/${edit.id}`, body);
  }, { invalidate: ["/agency/interviews", "/agency/dashboard"], success: "Interview updated.", onSuccess: () => setEdit(null) });
  return (
    <>
      <PageHeader title="Interviews" description="Scheduled from a requirement's shortlist. Students are notified of new and rescheduled interviews and reminded a day before." />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No interviews">Schedule one from a requirement once the student has consented to sharing.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>When</Th><Th>Candidate</Th><Th>Interview</Th><Th>Status</Th><Th>Outcome</Th><Th /></tr></thead>
              <tbody>
                {d.map((x) => (
                  <tr key={x.id}>
                    <Td className="num whitespace-nowrap">{fmtDate(x.scheduled_at, true)}</Td>
                    <Td className="font-medium text-ink">{x.student_name}</Td>
                    <Td>{x.title}{x.round_name ? ` · ${x.round_name}` : ""}<div className="text-xs text-ink-3">{humanize(x.mode)} · {x.duration_minutes} min{x.location ? ` · ${x.location}` : ""}</div></Td>
                    <Td><StatusBadge status={x.status} /></Td>
                    <Td className="max-w-56 text-sm text-ink-2">{x.outcome || "—"}</Td>
                    <Td className="text-right"><Button size="sm" onClick={() => setEdit({ id: x.id, status: x.status, outcome: x.outcome ?? "", notes: x.notes ?? "", location: x.location ?? "", when: toLocal(x.scheduled_at) })}>Update</Button></Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      <Modal open={!!edit} onClose={() => setEdit(null)} title="Update interview" footer={<><Button onClick={() => setEdit(null)}>Cancel</Button><Button variant="primary" loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
        {edit && (
          <div className="grid gap-3">
            <div className="grid grid-cols-2 gap-3">
              <Field label="Status"><Select value={edit.status} onChange={(e) => setEdit({ ...edit, status: e.target.value })} options={["scheduled", "completed", "cancelled", "no_show"]} /></Field>
              <Field label="Date & time" hint="Changing it notifies the student."><Input type="datetime-local" value={edit.when} onChange={(e) => setEdit({ ...edit, when: e.target.value })} /></Field>
            </div>
            <Field label="Location or link"><Input value={edit.location} onChange={(e) => setEdit({ ...edit, location: e.target.value })} /></Field>
            <Field label="Outcome"><Input value={edit.outcome} onChange={(e) => setEdit({ ...edit, outcome: e.target.value })} placeholder="Cleared to final round" /></Field>
            <Field label="Internal notes"><Textarea value={edit.notes} onChange={(e) => setEdit({ ...edit, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </>
  );
}
