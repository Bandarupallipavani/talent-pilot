"use client";

import { BookOpen, Plus, Search } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Badge, Button, EmptyState, Input, PageHeader, Panel, Query, Table, Td, Th } from "@/components/ui";
import { useApi } from "@/lib/hooks";

export default function PlaybooksPage() {
  const router = useRouter();
  const [q, setQ] = useState("");
  const list = useApi<any>("/playbooks", q.trim() ? { q: q.trim() } : undefined);
  const mine = useApi<any[]>("/student/interview-reports");
  return (
    <>
      <PageHeader
        title="Interview playbooks"
        description="What each company's interview process actually looks like: the rounds, the topics and the questions, shared anonymously by students who went through it."
        actions={<Link href="/student/playbooks/share"><Button variant="primary" icon={<Plus className="size-4" />}>Share an interview</Button></Link>}
      />
      <form className="mb-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); if (q.trim()) router.push(`/student/playbooks/company?name=${encodeURIComponent(q.trim())}`); }}>
        <Input placeholder="Search a company, e.g. Infosys" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search companies" />
        <Button type="submit" icon={<Search className="size-4" />} disabled={!q.trim()}>Open playbook</Button>
      </form>
      <Panel flush>
        <Query q={list} empty={(d) => !d.companies.length && (
          <EmptyState icon={<BookOpen className="size-6" />} title={q ? "No shared interviews for that company yet" : "No playbooks yet"}
            action={<Link href="/student/playbooks/share"><Button variant="primary">Share yours first</Button></Link>}>
            Playbooks are built from experiences students share. You can still open a company to see the skills its job postings ask for.
          </EmptyState>
        )}>
          {(d) => (
            <Table>
              <thead><tr><Th>Company</Th><Th className="text-right">Reports</Th><Th className="text-right">Difficulty</Th><Th>Latest</Th></tr></thead>
              <tbody>
                {d.companies.map((c: any) => (
                  <tr key={c.company_norm}>
                    <Td><Link className="font-medium text-ink hover:text-accent hover:underline" href={`/student/playbooks/company?name=${encodeURIComponent(c.company)}`}>{c.company}</Link></Td>
                    <Td className="num text-right">{c.report_count}</Td>
                    <Td className="num text-right">{c.difficulty} / 5</Td>
                    <Td className="text-ink-3">{c.latest_month ?? <span className="text-xs">Shown from {d.min_contributors} contributors</span>}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>
      {(mine.data?.length ?? 0) > 0 && (
        <Panel title="Your shared interviews" className="mt-6" flush>
          <ul>
            {mine.data!.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3 last:border-0">
                <div>
                  <Link href={`/student/playbooks/share?edit=${r.id}`} className="font-medium text-ink hover:text-accent hover:underline">{r.company_name}</Link>
                  <div className="text-xs text-ink-3">{r.role_title} · {r.rounds.length} round{r.rounds.length === 1 ? "" : "s"}</div>
                </div>
                <Badge tone={r.status === "published" ? "ok" : r.status === "flagged" ? "warn" : "neutral"}>{r.status === "flagged" ? "Under review" : r.status === "hidden" ? "Hidden" : "Published"}</Badge>
              </li>
            ))}
          </ul>
        </Panel>
      )}
    </>
  );
}
