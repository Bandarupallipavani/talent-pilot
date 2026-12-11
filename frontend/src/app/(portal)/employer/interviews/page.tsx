"use client";

import { useState } from "react";
import { Button, EmptyState, Field, Input, Modal, PageHeader, Panel, Query, Select, StatusBadge, Table, Td, Textarea, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

export default function EmployerInterviews() {
  const q = useApi<any[]>("/employer/interviews");
  const [edit, setEdit] = useState<any>(null);
  const save = useAction(() => api.patch(`/employer/interviews/${edit.id}`, { status: edit.status, outcome: edit.outcome || null, notes: edit.notes || null }), {
    invalidate: ["/employer/interviews", "/employer/dashboard"], success: "Interview updated.", onSuccess: () => setEdit(null),
  });
  return (
    <>
      <PageHeader title="Interviews" description="Interviews you scheduled with shared candidates." />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No interviews">Schedule one from a requirement&apos;s candidate list.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>When</Th><Th>Candidate</Th><Th>Interview</Th><Th>Status</Th><Th>Outcome</Th><Th /></tr></thead>
              <tbody>
                {d.map((x) => (
                  <tr key={x.id}>
                    <Td className="num whitespace-nowrap">{fmtDate(x.scheduled_at, true)}</Td>
                    <Td className="font-medium text-ink">{x.consent_active ? x.candidate_name ?? "—" : <span className="font-normal text-ink-3" title="The student withdrew consent to share their profile with you.">Consent withdrawn</span>}</Td>
                    <Td>{x.title}{x.round_name ? ` · ${x.round_name}` : ""}<div className="text-xs text-ink-3">{humanize(x.mode)} · {x.duration_minutes} min{x.location ? ` · ${x.location}` : ""}</div></Td>
                    <Td><StatusBadge status={x.status} /></Td>
                    <Td className="max-w-56 text-ink-2">{x.outcome || "—"}</Td>
                    <Td className="text-right"><Button size="sm" onClick={() => setEdit({ id: x.id, status: x.status, outcome: x.outcome ?? "", notes: x.notes ?? "" })}>Update</Button></Td>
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
            <Field label="Status"><Select value={edit.status} onChange={(e) => setEdit({ ...edit, status: e.target.value })} options={["scheduled", "completed", "cancelled", "no_show"]} /></Field>
            <Field label="Outcome"><Input value={edit.outcome} onChange={(e) => setEdit({ ...edit, outcome: e.target.value })} /></Field>
            <Field label="Notes"><Textarea value={edit.notes} onChange={(e) => setEdit({ ...edit, notes: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
    </>
  );
}
