"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { Badge, Button, PageHeader, Panel, Query, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { humanize } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

function QuestionCard({ sid, q, n, prior }: { sid: string; q: any; n: number; prior?: any }) {
  const [text, setText] = useState(prior?.answer ?? "");
  const [ev, setEv] = useState<any>(prior?.evaluation ?? null);
  const submit = useAction(() => api.post(`/student/interview-prep/${sid}/answer`, { question_id: q.id, answer: text }), {
    invalidate: [`/student/interview-prep/${sid}`, "/student/interview-prep"],
    onSuccess: (r: any) => setEv(r.evaluation),
  });
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  return (
    <Panel
      title={<span className="flex items-center gap-2"><span className="num text-ink-3">{n}.</span> <Badge tone={q.type === "behavioral" || q.type === "hr" ? "info" : "accent"}>{humanize(q.type)}</Badge>{q.skill && <span className="text-xs font-normal text-ink-3">{q.skill}</span>}</span>}
      actions={ev && <span className="num text-sm font-semibold text-ink">{ev.score}<span className="text-ink-3">/100</span></span>}
    >
      <p className="mb-3 text-sm font-medium text-ink">{q.question}</p>
      <Textarea className="min-h-28" value={text} onChange={(e) => setText(e.target.value)} placeholder="Type your answer as you'd say it." aria-label={`Answer to question ${n}`} />
      <div className="mt-2 flex items-center justify-between">
        <span className="num text-xs text-ink-3">{words} words</span>
        <Button size="sm" variant="primary" disabled={!text.trim()} loading={submit.isPending} onClick={() => submit.mutate()}>{ev ? "Re-evaluate" : "Get feedback"}</Button>
      </div>
      {ev && (
        <div className="mt-3 grid gap-3 border-t border-line pt-3 text-sm sm:grid-cols-2">
          <div><div className="mb-1 text-xs font-medium text-ok">Strengths</div><ul className="list-disc space-y-0.5 pl-4 text-ink-2">{(ev.strengths ?? []).map((s: string, i: number) => <li key={i}>{s}</li>)}{!ev.strengths?.length && <li className="list-none text-ink-3">—</li>}</ul></div>
          <div><div className="mb-1 text-xs font-medium text-warn">To improve</div><ul className="list-disc space-y-0.5 pl-4 text-ink-2">{(ev.improvements ?? []).map((s: string, i: number) => <li key={i}>{s}</li>)}{!ev.improvements?.length && <li className="list-none text-ink-3">—</li>}</ul></div>
          <p className="text-xs text-ink-3 sm:col-span-2">Feedback by {ev.method === "llm" ? "AI coach" : "rule-based checks (AI coaching not configured)"}.</p>
        </div>
      )}
    </Panel>
  );
}

export default function PrepSession() {
  const { id } = useParams<{ id: string }>();
  const q = useApi<any>(`/student/interview-prep/${id}`);
  return (
    <Query q={q}>
      {(s) => {
        const answered = Object.keys(s.answers ?? {}).length;
        return (
          <>
            <Link href="/student/interview-prep" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Interview prep</Link>
            <PageHeader
              title={s.title}
              description={`${answered} of ${s.questions.length} answered`}
              actions={<div className="text-right"><div className="text-xs text-ink-3">Readiness</div><div className="num text-2xl font-semibold text-ink">{s.readiness_score != null ? Math.round(s.readiness_score) : "—"}</div></div>}
            />
            <p className="mb-4 text-xs text-ink-3">Questions come from a curated bank, chosen for your skills, projects and the job&apos;s requirements.</p>
            <div className="space-y-4">{s.questions.map((qq: any, i: number) => <QuestionCard key={qq.id} sid={s.id} q={qq} n={i + 1} prior={s.answers?.[qq.id]} />)}</div>
          </>
        );
      }}
    </Query>
  );
}
