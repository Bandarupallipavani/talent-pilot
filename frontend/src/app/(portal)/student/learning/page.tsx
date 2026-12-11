"use client";

import { ExternalLink, GitBranch, RefreshCw, Star } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Badge, Button, EmptyState, Field, Input, Notice, PageHeader, Panel, Query, Select, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import { useAction, useApi, useWorkflow } from "@/lib/hooks";
import { useQueryClient } from "@tanstack/react-query";

const STATUS: Record<string, { label: string; tone: "ok" | "info" | "neutral" }> = {
  practiced: { label: "Seen in your code", tone: "ok" },
  on_resume: { label: "On your resume, not in your code yet", tone: "info" },
  new: { label: "New to you", tone: "neutral" },
};
const LEVEL: Record<string, string> = { foundation: "Foundation", intermediate: "Intermediate", advanced: "Advanced" };

function GitHubPanel({ conn, gh, onQueued }: { conn: any; gh: any; onQueued: (id: string | null) => void }) {
  const [login, setLogin] = useState("");
  const connectOAuth = useAction(() => api.get<{ auth_url: string }>("/connections/github/start", { return_to: "/student/learning" }), {
    onSuccess: (r) => { window.location.href = r.auth_url; },
  });
  const linkUser = useAction(() => api.post("/connections/github/username", { login: login.trim() }), {
    invalidate: ["/connections", "/learning"], success: "GitHub linked. Reading your public repositories…", onSuccess: (r) => onQueued(r.workflow_run_id),
  });
  const analyze = useAction(() => api.post("/learning/analyze"), { success: "Re-reading your repositories…", onSuccess: (r) => onQueued(r.workflow_run_id) });
  const disconnect = useAction(() => api.del("/connections/github"), { invalidate: ["/connections", "/learning"], success: "GitHub disconnected and its analysis deleted." });
  const acct = conn?.github?.account;

  if (!acct) {
    return (
      <Panel title="Connect GitHub" description="The learning agent reads your public repositories to see which architectures and practices your code already shows, then suggests what to learn next for the jobs you match.">
        <div className="grid gap-5 md:grid-cols-2">
          <div className="space-y-2 text-sm text-ink-2">
            <p className="font-medium text-ink">Sign in with GitHub</p>
            <p>Read-only access to your public profile (<code>read:user</code>). TalentPilot never writes to GitHub and never reads private code.</p>
            {conn?.github?.configured
              ? <Button variant="primary" icon={<GitBranch className="size-4" />} loading={connectOAuth.isPending} onClick={() => connectOAuth.mutate()}>Connect GitHub</Button>
              : <p className="text-xs text-ink-3">GitHub sign-in isn&apos;t configured on this server (needs <code>GITHUB_CLIENT_ID</code>/<code>GITHUB_CLIENT_SECRET</code>). You can still link by username.</p>}
          </div>
          <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); if (login.trim()) linkUser.mutate(); }}>
            <Field label="Or link by username" hint="Public repositories only. Shown as unverified, because a username alone doesn't prove the account is yours.">
              <Input value={login} onChange={(e) => setLogin(e.target.value)} placeholder="your-github-username" autoComplete="off" spellCheck={false} />
            </Field>
            <Button type="submit" disabled={!login.trim()} loading={linkUser.isPending}>Link username</Button>
          </form>
        </div>
      </Panel>
    );
  }

  return (
    <Panel
      title={<span className="flex items-center gap-2"><a href={acct.profile_url ?? `https://github.com/${acct.username}`} target="_blank" rel="noopener" className="hover:underline">{acct.username}</a>
        <Badge tone={acct.verified ? "ok" : "warn"}>{acct.verified ? "Verified with GitHub sign-in" : "Unverified (linked by username)"}</Badge></span>}
      actions={<div className="flex gap-2">
        <Button size="sm" icon={<RefreshCw className="size-4" />} loading={analyze.isPending} onClick={() => analyze.mutate()}>Re-analyse</Button>
        <Button size="sm" variant="ghost" loading={disconnect.isPending} onClick={() => disconnect.mutate()}>Disconnect</Button>
      </div>}
    >
      {!gh?.analyzed_at ? <p className="text-sm text-ink-3">No analysis yet. It runs in the background after connecting; use Re-analyse if it didn&apos;t start.</p> : (
        <div className="space-y-3 text-sm">
          <p className="text-ink-3">Analysed {timeAgo(gh.analyzed_at)}: {gh.repos_listed} public repositories (forks and archived excluded), {gh.repos_scanned} scanned file-by-file.</p>
          {gh.languages?.length > 0 && (
            <div>
              <div className="flex h-2 overflow-hidden rounded-full bg-surface-2" aria-hidden>
                {gh.languages.map((l: any, i: number) => <span key={l.name} style={{ width: `${l.share}%`, opacity: 1 - i * 0.07 }} className="bg-accent first:rounded-l-full" />)}
              </div>
              <p className="mt-1.5 text-xs text-ink-3">{gh.languages.slice(0, 8).map((l: any) => `${l.name} ${l.share}%`).join(" · ")}</p>
            </div>
          )}
          {Object.keys(gh.frameworks ?? {}).length > 0 && (
            <div className="flex flex-wrap gap-1.5">{Object.entries(gh.frameworks).slice(0, 16).map(([f, repos]: any) => <Badge key={f}>{f} · {repos.length}</Badge>)}</div>
          )}
          <p className="text-xs text-ink-3">These findings guide your learning path only. They are never added to your resume or shown to employers.</p>
        </div>
      )}
    </Panel>
  );
}

function Examples({ trackKey, language }: { trackKey: string; language?: string }) {
  const q = useApi<any>(`/learning/tracks/${trackKey}/examples`, language ? { language } : undefined, { staleTime: 3600_000 } as any);
  return (
    <Query q={q} empty={(d) => !d.items.length && <p className="text-sm text-ink-3">GitHub search returned nothing for this track.</p>}>
      {(d) => (
        <ul className="divide-y divide-line">
          {d.items.map((r: any) => (
            <li key={r.full_name} className="py-2">
              <a href={r.url} target="_blank" rel="noopener" className="inline-flex items-center gap-1 font-medium text-ink hover:text-accent hover:underline">{r.full_name}<ExternalLink className="size-3" /></a>
              <span className="ml-2 inline-flex items-center gap-0.5 text-xs text-ink-3"><Star className="size-3" />{r.stars.toLocaleString()}{r.language ? ` · ${r.language}` : ""}</span>
              {r.description && <p className="text-xs text-ink-2">{r.description}</p>}
            </li>
          ))}
          <li className="pt-2 text-xs text-ink-3">Live from GitHub search (<code>{d.query}</code>), most-starred first. Read the code; stars aren&apos;t a quality guarantee.</li>
        </ul>
      )}
    </Query>
  );
}

function TrackCard({ t, language, jobs }: { t: any; language?: string; jobs: number }) {
  const [open, setOpen] = useState(false);
  const [examples, setExamples] = useState(false);
  const s = STATUS[t.status];
  return (
    <article className="rounded-lg border border-line bg-surface">
      <button className="flex w-full items-start gap-3 p-4 text-left" onClick={() => setOpen(!open)} aria-expanded={open}>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="font-semibold text-ink">{t.title}</h3>
            <Badge tone={s.tone}>{s.label}</Badge>
            <span className="text-xs text-ink-3">{LEVEL[t.level]} · {t.category === "architecture" ? "Architecture" : "Engineering practice"}</span>
          </div>
          <p className="mt-1 text-sm text-ink-2">{t.summary}</p>
          <p className="mt-1 text-xs text-ink-3">{t.why.join(" · ")}</p>
        </div>
        {jobs > 0 && <div className="shrink-0 text-right"><div className="num text-lg font-semibold text-ink">{t.demand}</div><div className="text-[11px] text-ink-3">of {jobs} jobs</div></div>}
      </button>
      {open && (
        <div className="space-y-4 border-t border-line p-4 text-sm">
          <div className="grid gap-4 md:grid-cols-2">
            <div><h4 className="mb-1 font-medium text-ink">When it fits</h4><ul className="list-disc space-y-0.5 pl-5 text-ink-2">{t.when_to_use.map((x: string) => <li key={x}>{x}</li>)}</ul></div>
            <div><h4 className="mb-1 font-medium text-ink">Trade-offs</h4><ul className="list-disc space-y-0.5 pl-5 text-ink-2">{t.trade_offs.map((x: string) => <li key={x}>{x}</li>)}</ul></div>
          </div>
          <div><h4 className="mb-1 font-medium text-ink">Concepts to know</h4><div className="flex flex-wrap gap-1.5">{t.concepts.map((c: string) => <Badge key={c}>{c}</Badge>)}</div></div>
          <div className="rounded-md bg-surface-2 p-3">
            <h4 className="font-medium text-ink">Build it: {t.project.title}</h4>
            <p className="mt-1 text-ink-2">{t.project.brief}{t.suggested_stack ? ` Use ${t.suggested_stack}, which your repositories already use, so the new idea is the only new thing.` : ""}</p>
            <ol className="mt-2 list-decimal space-y-0.5 pl-5 text-ink-2">{t.project.milestones.map((m: string) => <li key={m}>{m}</li>)}</ol>
          </div>
          {t.evidence.length > 0 && (
            <div><h4 className="mb-1 font-medium text-ink">Where your code already shows it</h4>
              <ul className="space-y-0.5 text-ink-2">{t.evidence.map((e: any, i: number) => <li key={i}><a className="text-accent hover:underline" href={e.url} target="_blank" rel="noopener">{e.repo}</a>: <span className="text-ink-3">{e.evidence}</span></li>)}</ul>
            </div>
          )}
          <div>
            {!examples ? <Button size="sm" onClick={() => setExamples(true)}>Show real open-source examples</Button>
              : <><h4 className="mb-1 font-medium text-ink">Open-source examples{language ? ` (${language} first)` : ""}</h4><Examples trackKey={t.key} language={language} /></>}
          </div>
        </div>
      )}
    </article>
  );
}

function LearningInner() {
  const sp = useSearchParams();
  const qc = useQueryClient();
  const conn = useApi<any>("/connections");
  const q = useApi<any>("/learning");
  const [runId, setRunId] = useState<string | null>(null);
  const run = useWorkflow(runId);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    if (sp.get("connected") === "github") toast.success("GitHub connected. Reading your public repositories…");
    if (sp.get("connect_error")) toast.error(sp.get("connect_error") === "github_in_use" ? "That GitHub account is already linked to another TalentPilot user." : "GitHub sign-in didn't complete.");
  }, [sp]);
  useEffect(() => {
    const s = run.data?.status;
    if (s === "succeeded" || s === "completed") { qc.invalidateQueries({ queryKey: ["/learning"] }); qc.invalidateQueries({ queryKey: ["/connections"] }); }
    if (s === "failed") toast.error(run.data?.error || "The GitHub analysis failed.");
  }, [run.data?.status, run.data?.error, qc]);
  const running = run.data && (run.data.status === "queued" || run.data.status === "running");
  // Analysis started from the OAuth callback: keep polling the page until it lands.
  const pending = sp.get("connected") === "github" && !q.data?.github?.analyzed_at;
  useEffect(() => {
    if (!pending) return;
    const t = setInterval(() => qc.invalidateQueries({ queryKey: ["/learning"] }), 3000);
    return () => clearInterval(t);
  }, [pending, qc]);

  const tracks = useMemo(() => (q.data?.tracks ?? []).filter((t: any) => filter === "all" || t.category === filter || t.status === filter), [q.data, filter]);
  const lang = q.data?.github?.primary_language ?? undefined; // first programming language (not CSS/HTML/shell)

  return (
    <>
      <PageHeader title="Learning" description="Architectures and engineering practices that senior engineers are expected to know, ordered by what your matched jobs ask for, and checked against what your own GitHub code already shows." />
      <div className="space-y-4">
        {conn.data && <GitHubPanel conn={conn.data} gh={q.data?.github} onQueued={setRunId} />}
        {(running || pending) && <Notice tone="info" title="Reading your repositories">This takes a few seconds to a minute, depending on how many public repositories you have.</Notice>}
        <Query q={q}>
          {(d) => (
            <section>
              <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h2 className="text-base font-semibold text-ink">Your learning path</h2>
                  <p className="text-sm text-ink-3">{d.jobs_considered ? `Ranked by how many of your top ${d.jobs_considered} matched jobs mention each topic, then by what's new to you.` : "Once you have job matches, this is ranked by what those jobs ask for."}</p>
                </div>
                <div className="w-56"><Select aria-label="Filter tracks" value={filter} onChange={(e) => setFilter(e.target.value)} options={[
                  { value: "all", label: "All topics" }, { value: "architecture", label: "Architectures" }, { value: "engineering", label: "Engineering practices" },
                  { value: "new", label: "New to me" }, { value: "practiced", label: "Already in my code" }]} /></div>
              </div>
              {tracks.length ? <div className="space-y-2">{tracks.map((t: any) => <TrackCard key={t.key} t={t} language={lang} jobs={d.jobs_considered} />)}</div>
                : <EmptyState title="Nothing in this filter" />}
            </section>
          )}
        </Query>
      </div>
    </>
  );
}

export default function LearningPage() {
  return <Suspense fallback={<Spinner />}><LearningInner /></Suspense>;
}
