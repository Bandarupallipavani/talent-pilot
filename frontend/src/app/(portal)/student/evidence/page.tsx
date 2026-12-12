"use client";

import { BadgeCheck, Copy, ExternalLink, ShieldX } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { EvidenceCard, type Evidence } from "@/components/trust";
import { Badge, Button, EmptyState, Notice, PageHeader, Panel, Query, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const verifyUrl = (id: string) => `${typeof window === "undefined" ? "" : window.location.origin}/verify/${id}`;

export default function EvidencePage() {
  const q = useApi<any>("/student/evidence");
  const issue = useAction((sid: string) => api.post("/student/evidence", { session_id: sid }), { invalidate: ["/student/evidence"], success: "Badge issued. Share it from the list below." });
  const share = useAction((v: { id: string; on: boolean }) => api.patch(`/student/evidence/${v.id}`, { shared_with_employers: v.on }), {
    invalidate: ["/student/evidence"], success: (r: any) => (r.shared_with_employers ? "Employers who can see your profile will now see this badge." : "Badge hidden from employers."),
  });
  const revoke = useAction((id: string) => api.post(`/student/evidence/${id}/revoke`), { invalidate: ["/student/evidence"], success: "Badge revoked. Its link now shows it as revoked." });
  const copy = async (id: string) => {
    try {
      await navigator.clipboard.writeText(verifyUrl(id));
      toast.success("Verification link copied.");
    } catch {
      toast.error("Couldn't copy. Open the link and copy it from the address bar.");
    }
  };

  return (
    <>
      <PageHeader
        title="Skill evidence"
        description="Turn completed InterviewForge assessments into signed badges that anyone can verify. The scores come straight from InterviewForge, so they can't be edited, and you decide which badges employers see."
      />
      <Query q={q}>
        {(d) => (
          <div className="space-y-6">
            {!d.configured && <Notice tone="warn" title="The practice area isn't set up on this server">Skill badges are issued from InterviewForge results. Ask your administrator to configure it.</Notice>}
            {d.configured && !d.reachable && <Notice tone="warn" title="InterviewForge can't be reached right now">Your existing badges still work. New results will show up here once it&apos;s back.</Notice>}
            {d.reachable && !d.linked && (
              <Notice tone="info" title="Open the practice area once to link your account" actions={<Link href="/student/interview-prep"><Button size="sm">Go to interview prep</Button></Link>}>
                Then take a subject test, diagnostic or interview round. Completed, scored results appear here.
              </Notice>
            )}

            {d.available?.length > 0 && (
              <Panel title="Results you can turn into badges" description="Completed, scored assessments. Practice sessions don’t count." flush>
                <ul>
                  {d.available.map((s: any) => (
                    <li key={s.id} className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-3 last:border-0">
                      <div>
                        <div className="font-medium text-ink">{s.title}</div>
                        <div className="text-xs text-ink-3">{fmtDate(s.ended_at, true)} · {s.questions} questions{s.time_limit_sec ? ` · ${Math.round(s.time_limit_sec / 60)} min` : ""}{s.tab_switches ? ` · ${s.tab_switches} tab switches` : ""}</div>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="num text-lg font-semibold text-ink">{Math.round(s.score)}<span className="text-xs text-ink-3">/100</span></span>
                        {s.passed === true && <Badge tone="ok">Passed</Badge>}
                        <Button size="sm" variant="primary" icon={<BadgeCheck className="size-4" />} loading={issue.isPending && issue.variables === s.id} onClick={() => issue.mutate(s.id)}>Create badge</Button>
                      </div>
                    </li>
                  ))}
                </ul>
              </Panel>
            )}

            <Panel title="Your badges" description="A badge shows the conditions honestly (time limit, tab switches, grading), so a low-integrity result is visible as such.">
              {d.issued?.length ? (
                <div className="grid gap-4 lg:grid-cols-2">
                  {d.issued.map((e: Evidence) => (
                    <EvidenceCard key={e.id} e={e} actions={e.status === "revoked" ? undefined : (
                      <>
                        <Toggle checked={!!e.shared_with_employers} onChange={(on) => share.mutate({ id: e.id, on })} label="Show to employers" hint="Only employers who can already see your profile, with your consent" />
                        <div className="flex w-full flex-wrap gap-2">
                          <Button size="sm" icon={<Copy className="size-4" />} onClick={() => copy(e.id)}>Copy verify link</Button>
                          <a href={`/verify/${e.id}`} target="_blank" rel="noopener noreferrer"><Button size="sm" variant="ghost" icon={<ExternalLink className="size-4" />}>Open</Button></a>
                          <Button size="sm" variant="ghost" icon={<ShieldX className="size-4" />} onClick={() => confirm("Revoke this badge? Its link will show it as revoked, and this can't be undone.") && revoke.mutate(e.id)}>Revoke</Button>
                        </div>
                      </>
                    )} />
                  ))}
                </div>
              ) : <EmptyState title="No badges yet">Complete a subject test, diagnostic or interview round in the practice area, then create a badge from the result.</EmptyState>}
            </Panel>
            <p className="text-xs text-ink-3">Anyone with a badge&apos;s link can see it, including your name and score. Revoke a badge to withdraw it.</p>
          </div>
        )}
      </Query>
    </>
  );
}
