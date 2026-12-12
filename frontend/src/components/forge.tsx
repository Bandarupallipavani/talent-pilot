"use client";

/**
 * InterviewForge, TalentPilot's interview practice area, runs as its own service on this origin under /forge and is
 * shown here in a same-origin frame. Sign-in is single sign-on: TalentPilot issues a 60-second, single-use token and
 * the browser hands it to InterviewForge in a POST body (never a URL). A practice account is only created or linked
 * after the student agrees; every visit re-runs the sign-on, so a frame never shows someone else's session.
 */
import { ExternalLink, RefreshCw, Target } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Button, Checkbox, Field, Modal, Notice, Panel, Select, Spinner } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/hooks";

type Phase = "checking" | "off" | "consent" | "link" | "ready" | "error";
const FORGE_HEADERS = { "Content-Type": "application/json", "x-requested-with": "interviewforge" };

async function forge<T = any>(path: string, body?: unknown): Promise<{ status: number; data: T }> {
  const r = await fetch(`/forge/api${path}`, { method: body === undefined ? "GET" : "POST", headers: FORGE_HEADERS, credentials: "same-origin", body: body === undefined ? undefined : JSON.stringify(body) });
  const data = await r.json().catch(() => ({}));
  return { status: r.status, data };
}

/** Exchange a fresh TalentPilot token for an InterviewForge session. */
async function signOn(consent: boolean) {
  const { token } = await api.post<{ token: string }>("/forge/sso");
  return forge<{ user?: { email: string }; code?: string; error?: string }>("/auth/talentpilot", { token, consent });
}

export function PracticeArea({ path = "/app", initialJob }: { path?: string; initialJob?: string | null }) {
  const status = useApi<{ configured: boolean }>("/forge/status");
  const [phase, setPhase] = useState<Phase>("checking");
  const [message, setMessage] = useState<string | null>(null);
  const [agree, setAgree] = useState(false);
  const [busy, setBusy] = useState(false);
  const [src, setSrc] = useState(`/forge${path}`);
  const [jobOpen, setJobOpen] = useState(false);
  const frame = useRef<HTMLIFrameElement>(null);
  const opened = useRef(false);
  useEffect(() => {
    // Arriving from a playbook, debrief or job page: open "practise for a job" with that job chosen.
    if (phase === "ready" && initialJob && !opened.current) { opened.current = true; setJobOpen(true); }
  }, [phase, initialJob]);

  const connect = useCallback(async (consent: boolean) => {
    setBusy(true);
    try {
      const r = await signOn(consent);
      if (r.status === 200) { setPhase("ready"); setMessage(null); return; }
      setMessage(r.data.error ?? null);
      if (r.data.code === "consent_required") setPhase("consent");
      else if (r.data.code === "link_required") {
        // Make sure the sign-in form below isn't showing a leftover session, then let the student sign in to their account.
        await forge("/auth/logout", {});
        setSrc("/forge/login"); setPhase("link");
      } else if (r.status === 501) setPhase("off");
      else setPhase("error");
    } catch (e) {
      if (e instanceof ApiError && e.status === 503) setPhase("off");
      else { setPhase("error"); setMessage(e instanceof Error ? e.message : "The practice area didn't respond."); }
    } finally { setBusy(false); }
  }, []);

  useEffect(() => {
    if (status.data?.configured === false) setPhase("off");
    else if (status.data?.configured) void connect(false); // signs straight in only if this student already linked an account
  }, [status.data?.configured, connect]);

  if (status.isLoading || phase === "checking") return <Panel><Spinner label="Opening the practice area…" /></Panel>;

  if (phase === "off") {
    return (
      <Notice tone="info" title="The practice area isn't set up on this server">
        InterviewForge runs alongside TalentPilot under <code>/forge</code>. An administrator needs to deploy it and set the same single
        sign-on secret on both (<code>FORGE_SSO_SECRET</code> here, <code>TALENTPILOT_SSO_SECRET</code> there). See docs/INTEGRATIONS.md.
      </Notice>
    );
  }

  if (phase === "consent" || phase === "error") {
    return (
      <Panel title="Practice area: diagnostic, study plan and mock interviews" description="Multi-round AI mock interviews (technical, behavioural, HR), a coding practice environment, subject drills and a day-by-day plan.">
        <div className="max-w-2xl space-y-4 text-sm text-ink-2">
          {phase === "error" && message && <Notice tone="bad" title="Couldn't open the practice area">{message}</Notice>}
          <p>The practice area keeps its own account. To set it up, TalentPilot shares <strong>only your name and email</strong> with it. It doesn&apos;t share your resume, applications or matches. When you choose to practise for a specific job, only that job&apos;s description is sent.</p>
          <p>Your interview answers are scored by an AI model. They&apos;re practice feedback, not a prediction of any employer&apos;s decision. You can delete the practice account from its Settings page at any time.</p>
          <Checkbox checked={agree} onChange={setAgree} label="Create or link my practice account using my TalentPilot name and email, and let it use AI to review my answers." />
          <Button variant="primary" disabled={!agree} loading={busy} onClick={() => connect(true)}>Open the practice area</Button>
        </div>
      </Panel>
    );
  }

  return (
    <div className="space-y-3">
      {phase === "link" && (
        <Notice tone="info" title="You already have an InterviewForge account with this email" actions={
          <Button variant="primary" size="sm" loading={busy} disabled={!agree} onClick={async () => { await connect(true); setSrc(`/forge${path}`); }}>Link accounts</Button>}>
          <p>Sign in to it below, then link it, so your existing practice history carries over.</p>
          <div className="mt-2"><Checkbox checked={agree} onChange={setAgree} label="Link that account to my TalentPilot sign-in" /></div>
        </Notice>
      )}
      {phase === "ready" && (
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="primary" icon={<Target className="size-4" />} onClick={() => setJobOpen(true)}>Practise for one of my jobs</Button>
          <Button size="sm" icon={<RefreshCw className="size-4" />} onClick={() => frame.current?.contentWindow?.location.reload()}>Reload</Button>
          <a className="inline-flex items-center gap-1 text-sm text-accent hover:underline" href={src} target="_blank" rel="noopener">Open full screen <ExternalLink className="size-3.5" /></a>
        </div>
      )}
      <iframe
        ref={frame}
        key={src}
        src={src}
        title="InterviewForge practice area"
        // Same origin by design (it shares the TalentPilot origin under /forge); the microphone is for spoken answers.
        allow="microphone; clipboard-write"
        className="h-[calc(100vh-15rem)] min-h-[36rem] w-full rounded-lg border border-line bg-surface"
      />
      <JobPractice initialJob={initialJob} open={jobOpen} onClose={() => setJobOpen(false)} onReady={(id) => { setSrc(`/forge/jd/${id}`); setJobOpen(false); }} />
    </div>
  );
}

/** Send one TalentPilot job's description to the practice area's job-description mode. Nothing else is sent. */
function JobPractice({ open, onClose, onReady, initialJob }: { open: boolean; onClose: () => void; onReady: (jdId: string) => void; initialJob?: string | null }) {
  const apps = useApi<any[]>(open ? "/student/applications" : null);
  const matches = useApi<any>(open ? "/student/matches" : null, { size: 20 });
  const [jobId, setJobId] = useState(initialJob ?? "");
  const [hours, setHours] = useState("2");
  const [busy, setBusy] = useState(false);
  const options = new Map<string, string>();
  (apps.data ?? []).forEach((a) => options.set(a.job_id, `${a.job.title} · ${a.job.company_name} (applied)`));
  (matches.data?.items ?? []).forEach((m: any) => { const j = m.job ?? m; if (j?.id && !options.has(j.id)) options.set(j.id, `${j.title} · ${j.company_name} (match)`); });
  if (initialJob && !options.has(initialJob)) options.set(initialJob, "The job you came from");

  async function go() {
    setBusy(true);
    try {
      const ctx = await api.get<{ company: string; title: string; jd_text: string }>(`/forge/job-context/${jobId}`);
      if (ctx.jd_text.trim().length < 80) { toast.error("That job has too little description text to build an interview from."); return; }
      const r = await forge<{ jd?: { id: string }; error?: string }>("/jd", { company: ctx.company, jd_text: ctx.jd_text, daily_hours: Number(hours) });
      if (r.status !== 200 || !r.data.jd) { toast.error(r.data.error ?? "The practice area couldn't analyse that job."); return; }
      toast.success("Study plan and mock interview set up for this job.");
      onReady(r.data.jd.id);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong");
    } finally { setBusy(false); }
  }

  return (
    <Modal open={open} onClose={onClose} title="Practise for a specific job" footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" disabled={!jobId} loading={busy} onClick={go}>Build my plan</Button></>}>
      <div className="space-y-4">
        <Field label="Job" hint="Applied jobs and your top matches.">
          <Select value={jobId} onChange={(e) => setJobId(e.target.value)} options={[{ value: "", label: options.size ? "Choose a job…" : "Loading…" }, ...[...options].map(([value, label]) => ({ value, label }))]} />
        </Field>
        <Field label="Hours a day you can practise">
          <Select value={hours} onChange={(e) => setHours(e.target.value)} options={["1", "2", "3", "4", "6"]} />
        </Field>
        <p className="text-xs text-ink-3">Only this job&apos;s title, company and description are sent to the practice area. It reads the description for the skills and interview rounds to prepare, and this becomes your active practice plan there. Topics other students were asked at this company (from its playbook) are included too.</p>
      </div>
    </Modal>
  );
}
