"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, EmptyState, Field, Input, PageHeader, Panel, Query, Select, SkillList, StatusBadge, Table, Td, Th } from "@/components/ui";
import { fmtDate, humanize } from "@/lib/format";
import { useApi } from "@/lib/hooks";

export default function Requirements() {
  const [f, setF] = useState({ status: "", q: "" });
  const q = useApi<any[]>("/agency/requirements", { status: f.status || undefined, q: f.q || undefined });
  return (
    <>
      <PageHeader title="Hiring requirements" description="Roles you're filling — from HR emails, employer partners on TalentPilot, or entered by hand."
        actions={<Link href="/agency/requirements/new"><Button variant="primary" icon={<Plus className="size-4" />}>New requirement</Button></Link>} />
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <Field label="Search" className="w-64"><Input value={f.q} onChange={(e) => setF({ ...f, q: e.target.value })} placeholder="Job title" /></Field>
        <Field label="Status" className="w-40"><Select value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })} options={["", "draft", "open", "on_hold", "filled", "closed"]} /></Field>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No requirements" action={<Link href="/agency/requirements/new"><Button variant="primary">Create one</Button></Link>}>Paste an HR email or job description and the JD agent extracts the criteria.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>Role</Th><Th>Required skills</Th><Th className="text-right">Experience</Th><Th className="text-right">Eligible</Th><Th>Status</Th><Th>Created</Th></tr></thead>
              <tbody>
                {d.map((r) => (
                  <tr key={r.id} className="hover:bg-surface-2/50">
                    <Td>
                      <Link href={`/agency/requirements/${r.id}`} className="font-medium text-ink hover:text-accent hover:underline">{r.title}</Link>
                      <div className="text-xs text-ink-3">{r.company_name ?? "No company"}{r.openings > 1 ? ` · ${r.openings} openings` : ""}{r.source === "email" ? " · from email" : ""}</div>
                      {r.from_employer && <Badge tone="info" className="mt-1">Employer partner</Badge>}
                    </Td>
                    <Td className="max-w-72"><SkillList skills={r.required_skills} max={5} /></Td>
                    <Td className="num text-right">{r.min_experience_years != null ? `${r.min_experience_years}+ yrs` : "—"}</Td>
                    <Td className="num text-right">{r.eligible_candidates}</Td>
                    <Td><StatusBadge status={r.status} label={humanize(r.status)} /></Td>
                    <Td className="whitespace-nowrap text-ink-3">{fmtDate(r.created_at)}</Td>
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
