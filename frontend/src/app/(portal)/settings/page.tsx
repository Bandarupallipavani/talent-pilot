"use client";

import { Download, Play } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { ConnectedAccounts } from "@/components/connections";
import { ExtensionSettings } from "@/components/extension";
import { Button, EmptyState, Field, Input, Modal, Notice, PageHeader, Panel, Query, Select, StatusBadge, Tabs, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

type Tab = "account" | "notifications" | "privacy" | "monitor" | "extension" | "connections";
const PW_OK = (p: string) => p.length >= 10 && /[A-Za-z]/.test(p) && /\d/.test(p);

function Account() {
  const { user, reload } = useAuth();
  const [name, setName] = useState(user?.full_name ?? "");
  const [pw, setPw] = useState({ current: "", next: "", confirm: "" });
  const saveName = useAction(() => api.patch("/auth/me", { full_name: name.trim() }), { success: "Name updated.", onSuccess: () => reload() });
  const changePw = useAction(() => api.post("/auth/change-password", { current_password: pw.current, new_password: pw.next }), {
    success: "Password changed. Other sessions have been signed out.", onSuccess: () => setPw({ current: "", next: "", confirm: "" }),
  });
  const mismatch = pw.confirm.length > 0 && pw.next !== pw.confirm;
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Panel title="Profile">
        <div className="grid gap-3">
          <Field label="Full name"><Input value={name} onChange={(e) => setName(e.target.value)} /></Field>
          <Field label="Email" hint={user?.email_verified ? "Verified" : "Not verified"}><Input value={user?.email ?? ""} disabled /></Field>
          <Field label="Organization"><Input value={`${user?.org_name ?? ""} (${humanize(user?.org_kind ?? "")})`} disabled /></Field>
          <div><Button variant="primary" disabled={name.trim().length < 2 || name === user?.full_name} loading={saveName.isPending} onClick={() => saveName.mutate()}>Save</Button></div>
        </div>
      </Panel>
      <Panel title="Password">
        <form className="grid gap-3" onSubmit={(e) => { e.preventDefault(); changePw.mutate(); }}>
          <Field label="Current password"><Input type="password" autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></Field>
          <Field label="New password" hint="At least 10 characters, with a letter and a number." error={pw.next && !PW_OK(pw.next) ? "Too weak" : undefined}><Input type="password" autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></Field>
          <Field label="Confirm new password" error={mismatch ? "Doesn't match" : undefined}><Input type="password" autoComplete="new-password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} /></Field>
          <div><Button type="submit" variant="primary" disabled={!pw.current || !PW_OK(pw.next) || pw.next !== pw.confirm} loading={changePw.isPending}>Change password</Button></div>
        </form>
      </Panel>
    </div>
  );
}

function Notifications() {
  const { user, reload } = useAuth();
  const [prefs, setPrefs] = useState<any>(user?.notification_prefs ?? {});
  const cfg = useApi<any>("/config/public");
  const [perm, setPerm] = useState<string>(() => (typeof Notification === "undefined" ? "unsupported" : Notification.permission));
  const save = useAction((p: any) => api.patch("/auth/me", { notification_prefs: p }), { success: "Preferences saved.", onSuccess: () => reload() });
  const set = (p: any) => { setPrefs(p); save.mutate(p); };
  const email = prefs.email ?? {};
  const rows: [string, string, string][] = [
    ["new_job", "New strong matches", "Jobs above your match threshold"],
    ["approval", "Approvals needed", "Applications, consent requests and drafts waiting for you"],
    ["interview", "Interviews", "Invitations and 24-hour reminders"],
    ["hr", "Employer & HR replies", "Messages detected in your connected inbox"],
  ];
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Panel title="Email" description="In-app notifications are always on">
        <div className="divide-y divide-line">
          {rows.map(([k, label, hint]) => <Toggle key={k} label={label} hint={hint} checked={!!email[k]} onChange={(v) => set({ ...prefs, email: { ...email, [k]: v } })} />)}
          <Toggle label="Daily digest" hint="One summary email instead of individual ones" checked={!!prefs.daily_digest} onChange={(v) => set({ ...prefs, daily_digest: v })} />
        </div>
      </Panel>
      <Panel title="Browser">
        <div className="divide-y divide-line">
          <Toggle label="Desktop notifications" hint="Shown while TalentPilot is open in a background tab" checked={!!prefs.browser_push} onChange={(v) => set({ ...prefs, browser_push: v })} />
        </div>
        <div className="mt-3 text-sm text-ink-2">
          {perm === "unsupported" ? "This browser doesn't support notifications." : perm === "granted" ? "Browser permission granted." : perm === "denied" ? "Blocked in your browser settings — allow notifications for this site to receive them." : (
            <Button size="sm" onClick={async () => setPerm(await Notification.requestPermission())}>Allow browser notifications</Button>
          )}
        </div>
        {cfg.data && !cfg.data.vapid_public_key && <p className="mt-3 text-xs text-ink-3">Push while the site is closed needs VAPID keys on the server (not configured). Realtime alerts work while a tab is open.</p>}
      </Panel>
    </div>
  );
}

function Privacy() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const isStudent = user?.role === "student";
  const consents = useApi<any[]>(isStudent ? "/student/consents" : null);
  const [del, setDel] = useState({ open: false, password: "", confirm: "" });
  const decide = useAction(({ id, decision }: { id: string; decision: string }) => api.post(`/student/consents/${id}`, { decision }), {
    invalidate: ["/student/consents", "/student/me", "/student/dashboard"],
    success: (r: any) => ({ granted: "Consent granted.", denied: "Request declined.", revoked: "Consent revoked. They can no longer access your profile for this purpose." } as any)[r.status],
  });
  const remove = useAction(() => api.del("/auth/me", { password: del.password, confirm: del.confirm }), {
    success: "Your account and data have been deleted.",
    onSuccess: async () => { await logout(); router.replace("/"); },
  });
  const scopeLabel = (c: any) => c.scope === "agency_management" ? `Let ${c.grantee_name ?? "this agency"} manage your placement profile`
    : c.scope === "share_with_employer" ? `Share your profile with ${c.company_name ?? "an employer"}${c.requirement_title ? ` for “${c.requirement_title}”` : ""}` : humanize(c.scope);

  return (
    <div className="space-y-6">
      {isStudent && (
        <Panel title="Who can see your data" description="Agencies and employers only see your profile with your consent. You can revoke it any time." flush>
          <Query q={consents} empty={(d) => !d.length && <EmptyState title="No consent requests">When an agency or employer asks to access your profile, it appears here.</EmptyState>}>
            {(d) => (
              <ul className="divide-y divide-line">
                {d.map((c) => (
                  <li key={c.id} className={`flex flex-wrap items-center justify-between gap-3 px-4 py-3 ${c.status === "pending" ? "border-l-4 border-l-warn bg-warn-soft/40" : ""}`}>
                    <div className="min-w-0">
                      <div className="text-sm font-medium text-ink">{scopeLabel(c)}</div>
                      <div className="text-xs text-ink-3">Requested by {c.grantee_name ?? "—"} · {timeAgo(c.created_at)}{c.purpose ? ` · ${c.purpose}` : ""}{c.decided_at ? ` · decided ${fmtDate(c.decided_at)}` : ""}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={c.status} />
                      {c.status === "pending" && <>
                        <Button size="sm" variant="ghost" onClick={() => decide.mutate({ id: c.id, decision: "denied" })}>Decline</Button>
                        <Button size="sm" variant="warn" onClick={() => decide.mutate({ id: c.id, decision: "granted" })}>Grant</Button>
                      </>}
                      {c.status === "granted" && <Button size="sm" variant="danger" onClick={() => decide.mutate({ id: c.id, decision: "revoked" })}>Revoke</Button>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Query>
        </Panel>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Export your data">
          <p className="mb-3 text-sm text-ink-2">Download everything linked to your account as JSON: profile, resumes metadata, applications, consents and notifications.</p>
          <Button icon={<Download className="size-4" />} onClick={() => api.download("/auth/export", undefined, "talentpilot-export.json")}>Download export</Button>
        </Panel>
        <Panel title="Delete account">
          <p className="mb-3 text-sm text-ink-2">Permanently deletes your account, resumes and generated documents. This can&apos;t be undone.</p>
          <Button variant="danger" onClick={() => setDel({ open: true, password: "", confirm: "" })}>Delete my account…</Button>
        </Panel>
      </div>
      <Modal open={del.open} onClose={() => setDel({ ...del, open: false })} title="Delete your account permanently?"
        footer={<><Button onClick={() => setDel({ ...del, open: false })}>Cancel</Button><Button variant="danger" disabled={!del.password || del.confirm !== "DELETE"} loading={remove.isPending} onClick={() => remove.mutate()}>Delete permanently</Button></>}>
        <div className="grid gap-3">
          <Notice tone="bad" title="This removes your data for good">Resumes, tailored versions, applications and consents are deleted. Organization owners must remove other team members first.</Notice>
          <Field label="Your password"><Input type="password" autoComplete="current-password" value={del.password} onChange={(e) => setDel({ ...del, password: e.target.value })} /></Field>
          <Field label='Type "DELETE" to confirm'><Input value={del.confirm} onChange={(e) => setDel({ ...del, confirm: e.target.value })} /></Field>
        </div>
      </Modal>
    </div>
  );
}

function Monitor() {
  const q = useApi<any>("/student/monitor");
  const [m, setM] = useState({ enabled: true, frequency_minutes: 60, min_match_score: 60 });
  useEffect(() => { if (q.data) setM({ enabled: q.data.enabled, frequency_minutes: q.data.frequency_minutes, min_match_score: q.data.min_match_score }); }, [q.data]);
  const save = useAction(() => api.put("/student/monitor", m), { invalidate: ["/student/monitor", "/student/dashboard"], success: "Monitor settings saved." });
  const run = useAction(() => api.post("/student/monitor/run"), { success: "Checking for new jobs now." });
  return (
    <Panel title="Continuous job monitoring" description="The Monitoring agent checks new postings against your profile and alerts you about strong matches." actions={<Button size="sm" icon={<Play className="size-3.5" />} loading={run.isPending} onClick={() => run.mutate()}>Run now</Button>}>
      <div className="grid max-w-xl gap-4">
        <Toggle label="Monitoring enabled" checked={m.enabled} onChange={(v) => setM({ ...m, enabled: v })} />
        <Field label="Check every"><Select value={String(m.frequency_minutes)} onChange={(e) => setM({ ...m, frequency_minutes: Number(e.target.value) })} options={[[30, "30 minutes"], [60, "hour"], [180, "3 hours"], [720, "12 hours"], [1440, "day"]].map(([v, l]) => ({ value: String(v), label: String(l) }))} /></Field>
        <Field label={`Alert me at match score ≥ ${m.min_match_score}`} hint="Scores below 50 are rarely worth applying to.">
          <input type="range" min={30} max={95} step={5} value={m.min_match_score} onChange={(e) => setM({ ...m, min_match_score: Number(e.target.value) })} className="w-full accent-[var(--color-accent)]" />
        </Field>
        {q.data && <p className="text-xs text-ink-3">Last run {q.data.last_run_at ? timeAgo(q.data.last_run_at) : "never"} · next {q.data.next_run_at ? fmtDate(q.data.next_run_at, true) : "—"}{q.data.last_result?.new_jobs_considered != null ? ` · last run checked ${q.data.last_result.new_jobs_considered} new jobs, ${q.data.last_result.alerts ?? 0} alerts` : ""}</p>}
        <div><Button variant="primary" loading={save.isPending} onClick={() => save.mutate()}>Save</Button></div>
      </div>
    </Panel>
  );
}

function SettingsInner() {
  const { user } = useAuth();
  const sp = useSearchParams();
  const router = useRouter();
  const tabs: { id: Tab; label: string }[] = [
    { id: "account", label: "Account" }, { id: "notifications", label: "Notifications" }, { id: "privacy", label: "Privacy & data" },
    ...(user?.role === "student" ? [{ id: "monitor" as Tab, label: "Job monitor" }, { id: "extension" as Tab, label: "Browser extension" }, { id: "connections" as Tab, label: "Connected accounts" }] : []),
  ];
  const tab = (tabs.find((t) => t.id === sp.get("tab"))?.id ?? "account") as Tab;
  return (
    <>
      <PageHeader title="Settings" />
      <Tabs value={tab} onChange={(t) => router.replace(`/settings?tab=${t}`, { scroll: false })} tabs={tabs} />
      {tab === "account" && <Account />}
      {tab === "notifications" && <Notifications />}
      {tab === "privacy" && <Privacy />}
      {tab === "monitor" && <Monitor />}
      {tab === "extension" && <ExtensionSettings />}
      {tab === "connections" && <ConnectedAccounts />}
    </>
  );
}

export default function SettingsPage() {
  return <Suspense><SettingsInner /></Suspense>;
}
