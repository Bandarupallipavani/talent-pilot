"use client";

import { Download, Search, UserPlus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Badge, Button, EmptyState, Field, Input, Modal, Notice, PageHeader, Pagination, Panel, Query, Select, SkillList, StatusBadge, Table, TagInput, Td, Th, Toggle } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { humanize, years } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY_INVITE = { email: "", full_name: "", phone: "", location: "" };

export default function AgencyStudents() {
  const [f, setF] = useState({ q: "", skill: [] as string[], degree: "", status: "", page: 1 });
  const [semantic, setSemantic] = useState(false);
  const [sq, setSq] = useState("");
  const [runSq, setRunSq] = useState("");
  const list = useApi<Paged<any>>(semantic ? null : "/agency/students", { ...f, q: f.q || undefined, degree: f.degree || undefined, status: f.status || undefined, size: 25 });
  const sem = useApi<any[]>(semantic && runSq ? "/agency/students/semantic-search" : null, { q: runSq, limit: 30 });
  const [inv, setInv] = useState<typeof EMPTY_INVITE | null>(null);
  const [result, setResult] = useState<any>(null);
  const invite = useAction(() => api.post("/agency/students", { ...inv, phone: inv!.phone || null, location: inv!.location || null }), {
    invalidate: ["/agency/students", "/agency/dashboard"],
    onSuccess: (r: any) => { setInv(null); setResult(r); },
  });

  const rows = (items: any[]) => (
    <Table>
      <thead><tr><Th>Student</Th><Th>Degree</Th><Th className="text-right">Experience</Th><Th>Skills</Th><Th className="text-right">Profile</Th><Th>Status</Th>{semantic && <Th className="text-right">Similarity</Th>}</tr></thead>
      <tbody>
        {items.map((s) => (
          <tr key={s.id} className="hover:bg-surface-2/50">
            <Td>
              <Link href={`/agency/students/${s.id}`} className="font-medium text-ink hover:text-accent hover:underline">{s.full_name}</Link>
              <div className="text-xs text-ink-3">{s.headline || s.email}</div>
              {s.invited && <Badge tone="warn" className="mt-1">Invite not accepted</Badge>}
            </Td>
            <Td>{s.highest_degree ? humanize(s.highest_degree) : "—"}</Td>
            <Td className="num text-right">{years(s.experience_months)}</Td>
            <Td className="max-w-72"><SkillList skills={s.skills} max={5} /></Td>
            <Td className="num text-right">{s.completeness}%</Td>
            <Td><StatusBadge status={s.placement_status} /></Td>
            {semantic && <Td className="num text-right">{Math.round((s.similarity ?? 0) * 100)}%</Td>}
          </tr>
        ))}
      </tbody>
    </Table>
  );

  return (
    <>
      <PageHeader
        title="Students"
        description="Students your agency manages. Sharing any student with an employer needs that student's separate consent."
        actions={<>
          <Button icon={<Download className="size-4" />} onClick={() => api.download("/agency/students-export", undefined, "students.csv")}>Export CSV</Button>
          <Button variant="primary" icon={<UserPlus className="size-4" />} onClick={() => setInv({ ...EMPTY_INVITE })}>Add student</Button>
        </>}
      />
      {result && (
        <div className="mb-4">
          {result.status === "consent_requested" ? (
            <Notice tone="info" title="This student already has an account">We&apos;ve asked them to approve your agency. They&apos;ll appear here once they accept.</Notice>
          ) : result.invite_email === "sent" ? (
            <Notice tone="ok" title="Invitation emailed">The student sets a password from the link and confirms your agency in their privacy settings.</Notice>
          ) : (
            <Notice tone="warn" title="Student created, but the invitation email wasn't sent" actions={<Button size="sm" onClick={() => navigator.clipboard.writeText(result.invite_link).then(() => setResult({ ...result, copied: true }))}>{result.copied ? "Copied" : "Copy link"}</Button>}>
              Outbound email isn&apos;t configured. Share this one-time link with the student yourself (valid 7 days):
              <div className="num mt-1 break-all text-xs">{result.invite_link}</div>
            </Notice>
          )}
        </div>
      )}
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <Toggle label="Semantic search" checked={semantic} onChange={setSemantic} />
        {semantic ? (
          <form className="flex flex-1 items-end gap-2" onSubmit={(e) => { e.preventDefault(); setRunSq(sq.trim()); }}>
            <Field label="Describe the candidate" className="flex-1"><Input value={sq} onChange={(e) => setSq(e.target.value)} placeholder="backend developer who has built REST APIs with Python and Postgres" /></Field>
            <Button type="submit" icon={<Search className="size-4" />} disabled={!sq.trim()}>Search</Button>
          </form>
        ) : (
          <>
            <Field label="Name, email or headline" className="w-60"><Input value={f.q} onChange={(e) => setF({ ...f, q: e.target.value, page: 1 })} /></Field>
            <Field group label="Has all skills" className="min-w-60 flex-1"><TagInput value={f.skill} onChange={(v) => setF({ ...f, skill: v, page: 1 })} max={8} placeholder="Python, React" aria-label="Skill filter" /></Field>
            <Field label="Degree" className="w-36"><Select value={f.degree} onChange={(e) => setF({ ...f, degree: e.target.value, page: 1 })} options={["", "diploma", "bachelor", "master", "phd"]} /></Field>
            <Field label="Status" className="w-36"><Select value={f.status} onChange={(e) => setF({ ...f, status: e.target.value, page: 1 })} options={["", "searching", "placed", "paused"]} /></Field>
          </>
        )}
      </div>
      <Panel flush>
        {semantic ? (
          !runSq ? <EmptyState title="Describe who you're looking for">Ranks students by meaning, not exact keywords.</EmptyState> : (
            <Query q={sem} empty={(d) => !d.length && <EmptyState title="No students with parsed profiles yet" />}>{(d) => rows(d)}</Query>
          )
        ) : (
          <Query q={list} empty={(d) => !d.items.length && <EmptyState title="No students found" action={<Button variant="primary" onClick={() => setInv({ ...EMPTY_INVITE })}>Add student</Button>} />}>
            {(d) => <>{rows(d.items)}<div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={(p) => setF({ ...f, page: p })} /></div></>}
          </Query>
        )}
      </Panel>

      <Modal open={!!inv} onClose={() => setInv(null)} title="Add a student" footer={<><Button onClick={() => setInv(null)}>Cancel</Button><Button variant="primary" disabled={!inv?.email || (inv?.full_name.length ?? 0) < 2} loading={invite.isPending} onClick={() => invite.mutate()}>Invite</Button></>}>
        {inv && (
          <div className="grid gap-3">
            <p className="text-sm text-ink-3">We create their account and send an invitation. They confirm your agency&apos;s access, and control what&apos;s shared with employers.</p>
            <Field label="Full name"><Input value={inv.full_name} onChange={(e) => setInv({ ...inv, full_name: e.target.value })} /></Field>
            <Field label="Email"><Input type="email" value={inv.email} onChange={(e) => setInv({ ...inv, email: e.target.value })} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Phone (optional)"><Input value={inv.phone} onChange={(e) => setInv({ ...inv, phone: e.target.value })} /></Field>
              <Field label="Location (optional)"><Input value={inv.location} onChange={(e) => setInv({ ...inv, location: e.target.value })} /></Field>
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
