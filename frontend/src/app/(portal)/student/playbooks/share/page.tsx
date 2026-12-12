"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { blankReport, fromPrefill, ReportFields, toBody, type ReportForm } from "@/components/insights";
import { Button, Notice, PageHeader, Panel, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

function fromReport(r: any): ReportForm {
  return {
    company_name: r.company_name, role_title: r.role_title, level: r.level, interviewed_on: r.interviewed_on, mode: r.mode, outcome: r.outcome,
    difficulty: String(r.difficulty), tips: r.tips ?? "",
    rounds: r.rounds.map((x: any) => ({ kind: x.kind, name: x.name ?? "", duration_minutes: x.duration_minutes ? String(x.duration_minutes) : "",
      topics: (x.topics ?? []).join(", "), questions: (x.questions ?? []).join("\n"), notes: x.notes ?? "" })),
  };
}

function Share() {
  const sp = useSearchParams();
  const router = useRouter();
  const editId = sp.get("edit");
  const interview = sp.get("interview");
  const application = sp.get("application");
  const company = sp.get("company");
  const meta = useApi<any>("/playbooks");
  const mine = useApi<any[]>(editId ? "/student/interview-reports" : null);
  const pre = useApi<any>(!editId && (interview || application) ? "/student/interview-reports/prefill" : null,
    { ...(interview ? { interview_id: interview } : {}), ...(application ? { application_id: application } : {}) });
  const [f, setF] = useState<ReportForm | null>(null);
  const existing = editId ? mine.data?.find((r) => r.id === editId) : null;

  useEffect(() => {
    if (f) return;
    if (editId) { if (existing) setF(fromReport(existing)); return; }
    if (interview || application) { if (pre.data) setF(fromPrefill(pre.data)); return; }
    setF({ ...blankReport(), company_name: company ?? "" });
  }, [f, editId, existing, interview, application, pre.data, company]);

  const done = (r: any) => router.push(`/student/playbooks/company?name=${encodeURIComponent(r.company_name)}`);
  const save = useAction(() => {
    const body = toBody(f!);
    return editId
      ? api.patch(`/student/interview-reports/${editId}`, { outcome: body.outcome, difficulty: body.difficulty, rounds: body.rounds, tips: body.tips })
      : api.post("/student/interview-reports", body);
  }, { invalidate: ["/student/interview-reports", "/playbooks"], success: (r: any) => (r.status === "flagged" ? "Saved. It will appear after a quick review." : "Thanks for sharing!"), onSuccess: done });
  const hide = useAction((hidden: boolean) => api.patch(`/student/interview-reports/${editId}`, { hidden }), { invalidate: ["/student/interview-reports"], success: "Updated." });
  const del = useAction(() => api.del(`/student/interview-reports/${editId}`), { invalidate: ["/student/interview-reports", "/playbooks"], success: "Deleted.", onSuccess: () => router.push("/student/playbooks") });

  const ready = f && meta.data;
  const valid = f && f.company_name.trim().length >= 2 && f.role_title.trim().length >= 2 && f.interviewed_on && f.rounds.some((r) => r.topics.trim() || r.questions.trim() || r.notes.trim());
  return (
    <>
      <Link href="/student/playbooks" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Playbooks</Link>
      <PageHeader title={editId ? "Edit your interview report" : "Share an interview"} description="Tell the next student what to expect. It takes about two minutes and is shown without your name." />
      {existing?.status === "flagged" && <div className="mb-4"><Notice tone="warn" title="Under review">Something in this report needs a quick check before it appears in the playbook.</Notice></div>}
      <Panel>
        {!ready ? <Spinner label="Loading…" /> : (
          <div className="space-y-5">
            <ReportFields f={f} setF={setF} kinds={meta.data.round_kinds} locked={!!editId} />
            <div className="flex flex-wrap justify-between gap-2 border-t border-line pt-4">
              <div className="flex gap-2">
                {editId && existing && existing.status !== "flagged" && <Button loading={hide.isPending} onClick={() => hide.mutate(existing.status !== "hidden")}>{existing.status === "hidden" ? "Show in playbook" : "Hide from playbook"}</Button>}
                {editId && <Button variant="danger" loading={del.isPending} onClick={() => confirm("Delete this report?") && del.mutate()}>Delete</Button>}
              </div>
              <Button variant="primary" disabled={!valid} loading={save.isPending} onClick={() => save.mutate()}>{editId ? "Save changes" : "Share"}</Button>
            </div>
          </div>
        )}
      </Panel>
    </>
  );
}

export default function SharePage() {
  return <Suspense><Share /></Suspense>;
}
