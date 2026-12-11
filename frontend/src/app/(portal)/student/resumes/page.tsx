"use client";

import { Download, RefreshCw, Star, Trash2, Upload } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { VersionDownloads } from "@/components/ats";
import { Badge, Button, EmptyState, FileButton, Modal, Notice, PageHeader, Panel, Query, StatusBadge, Table, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi, useWorkflow } from "@/lib/hooks";

const ACCEPT = ".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document";
const INV = ["/student/resumes", "/student/dashboard", "/student/me"];

function size(n: number) {
  return n > 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`;
}

export default function ResumesPage() {
  const resumes = useApi<any[]>("/student/resumes", undefined, {
    refetchInterval: (q: any) => ((q.state.data ?? []).some((r: any) => ["uploaded", "scanning", "parsing"].includes(r.status)) ? 2000 : false),
  } as any);
  const versions = useApi<any[]>("/student/versions");
  const history = useApi<any[]>("/student/ats");
  const [runId, setRunId] = useState<string | null>(null);
  const [del, setDel] = useState<any>(null);
  const wf = useWorkflow(runId);

  const upload = useAction((f: File) => api.upload("/student/resumes", f), {
    invalidate: INV, success: "Uploaded — scanning and reading it now.", onSuccess: (r: any) => setRunId(r.workflow_run_id),
  });
  const primary = useAction((id: string) => api.post(`/student/resumes/${id}/primary`), { invalidate: INV, success: "Primary resume set. Your profile and matches will refresh." });
  const reprocess = useAction((id: string) => api.post(`/student/resumes/${id}/reprocess`), { invalidate: INV, success: "Re-reading the resume.", onSuccess: (r: any) => setRunId(r.workflow_run_id) });
  const remove = useAction((id: string) => api.del(`/student/resumes/${id}`), { invalidate: INV, success: "Resume deleted.", onSuccess: () => setDel(null) });
  const busy = !!runId && (!wf.data || ["queued", "running"].includes(wf.data.status));

  return (
    <>
      <PageHeader
        title="Resumes"
        description="Every upload is scanned for malware and parsed into your profile. Tailored versions only reword or reorder what your resume already shows."
        actions={<FileButton accept={ACCEPT} onFile={(f) => upload.mutate(f)} loading={upload.isPending}><Upload className="size-4" /> Upload PDF or DOCX</FileButton>}
      />
      {busy && <div className="mb-4"><Notice tone="info" title="The Resume Intelligence agent is working">Scanning, extracting sections and updating your profile. This usually takes a few seconds.</Notice></div>}
      {wf.data?.status === "failed" && <div className="mb-4"><Notice tone="bad" title="Processing failed">{wf.data.error}</Notice></div>}

      <Panel title="Uploaded files" flush className="mb-6">
        <Query q={resumes} empty={(d) => !d.length && <EmptyState title="No resume yet" action={<FileButton accept={ACCEPT} onFile={(f) => upload.mutate(f)} loading={upload.isPending}>Upload PDF or DOCX</FileButton>}>Max 10 MB. Files with macros or embedded scripts are rejected.</EmptyState>}>
          {(d) => (
            <Table>
              <thead><tr><Th>File</Th><Th>Status</Th><Th>Sections found</Th><Th>Uploaded</Th><Th className="text-right">Actions</Th></tr></thead>
              <tbody>
                {d.map((r) => (
                  <tr key={r.id}>
                    <Td>
                      <div className="flex items-center gap-2 font-medium text-ink">{r.filename}{r.is_primary && <Badge tone="accent"><Star className="size-3" /> Primary</Badge>}</div>
                      <div className="num text-xs text-ink-3">{size(r.size_bytes)} · {r.mime_type.includes("pdf") ? "PDF" : "DOCX"}</div>
                    </Td>
                    <Td>
                      <StatusBadge status={r.status} />
                      {r.error && <div className="mt-1 max-w-56 text-xs text-bad">{r.error}</div>}
                      {r.scan_result && r.scan_result !== "clean" && <div className="mt-1 text-xs text-ink-3">Scan: {humanize(r.scan_result)}</div>}
                    </Td>
                    <Td className="max-w-64 text-xs text-ink-2">{(r.sections?.found ?? []).map(humanize).join(", ") || "—"}</Td>
                    <Td className="whitespace-nowrap text-ink-3">{timeAgo(r.created_at)}</Td>
                    <Td>
                      <div className="flex justify-end gap-1">
                        {!r.is_primary && r.status === "parsed" && <Button size="sm" onClick={() => primary.mutate(r.id)} loading={primary.isPending && primary.variables === r.id}>Make primary</Button>}
                        {r.status !== "rejected" && <Button size="sm" variant="ghost" icon={<RefreshCw className="size-3.5" />} onClick={() => reprocess.mutate(r.id)} aria-label="Re-read" title="Re-read this resume" />}
                        {r.status !== "rejected" && <Button size="sm" variant="ghost" icon={<Download className="size-3.5" />} onClick={() => api.download(`/student/resumes/${r.id}/download`, undefined, r.filename)} aria-label="Download" title="Download original" />}
                        <Button size="sm" variant="ghost" icon={<Trash2 className="size-3.5" />} onClick={() => setDel(r)} aria-label="Delete" title="Delete" />
                      </div>
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Query>
      </Panel>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Tailored versions" description="Created per job by the ATS Optimization agent" flush bodyClass="px-4">
          <Query q={versions} empty={(d) => !d.length && <p className="py-4 text-sm text-ink-3">None yet. Open a matched job and choose “Tailor resume”.</p>}>
            {(d) => <>{d.map((v) => <VersionDownloads key={v.id} v={v} />)}</>}
          </Query>
        </Panel>
        <Panel title="ATS checks" description="Estimates only — employers' own ATS may score differently" flush>
          <Query q={history} empty={(d) => !d.length && <p className="px-4 py-4 text-sm text-ink-3">No checks yet.</p>}>
            {(d) => (
              <Table>
                <thead><tr><Th>Job</Th><Th className="text-right">Before</Th><Th className="text-right">After</Th><Th>When</Th></tr></thead>
                <tbody>
                  {d.slice(0, 20).map((a) => (
                    <tr key={a.id}>
                      <Td><Link href={`/student/jobs/${a.job_id}`} className="text-ink hover:text-accent hover:underline">{a.job_title}</Link><div className="text-xs text-ink-3">{a.company_name}</div></Td>
                      <Td className="num text-right">{Math.round(a.before?.overall ?? 0)}</Td>
                      <Td className="num text-right">{a.after?.overall != null ? Math.round(a.after.overall) : "—"}</Td>
                      <Td className="whitespace-nowrap text-ink-3">{fmtDate(a.created_at)}</Td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            )}
          </Query>
        </Panel>
      </div>

      <Modal open={!!del} onClose={() => setDel(null)} title="Delete this resume?" footer={<><Button onClick={() => setDel(null)}>Cancel</Button><Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate(del.id)}>Delete permanently</Button></>}>
        <p className="text-sm text-ink-2"><strong>{del?.filename}</strong> will be removed from storage. This can&apos;t be undone. Your profile and tailored versions stay as they are.</p>
      </Modal>
    </>
  );
}
