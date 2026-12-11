"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { Button, EmptyState, PageHeader, Panel, Query, SkillList, StatusBadge, Table, Td, Th } from "@/components/ui";
import { fmtDate } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function EmployerRequirements() {
  const q = useApi<any[]>("/employer/requirements");
  return (
    <>
      <PageHeader title="Hiring requirements" description="Share a requirement with a partner agency. They rank their students, ask each one for consent, and send you only those who agree."
        actions={<Link href="/employer/requirements/new"><Button variant="primary" icon={<Plus className="size-4" />}>New requirement</Button></Link>} />
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No requirements" action={<Link href="/employer/requirements/new"><Button variant="primary">Create one</Button></Link>} />}>
          {(d) => (
            <Table>
              <thead><tr><Th>Role</Th><Th>Required skills</Th><Th>Shared with</Th><Th className="text-right">Candidates</Th><Th>Status</Th><Th>Created</Th></tr></thead>
              <tbody>
                {d.map((r) => (
                  <tr key={r.id} className="hover:bg-surface-2/50">
                    <Td><Link href={`/employer/requirements/${r.id}`} className="font-medium text-ink hover:text-accent hover:underline">{r.title}</Link><div className="text-xs text-ink-3">{r.openings} opening{r.openings > 1 ? "s" : ""}</div></Td>
                    <Td className="max-w-72"><SkillList skills={r.required_skills} max={5} /></Td>
                    <Td>{r.shared_with ?? <span className="text-ink-3">Not shared</span>}</Td>
                    <Td className="num text-right">{r.candidates}</Td>
                    <Td><StatusBadge status={r.status} /></Td>
                    <Td className="text-ink-3">{fmtDate(r.created_at)}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
    </>
  );
}
