"use client";

import { ClipboardPaste, Mail, PenLine, RefreshCw, Send, ShieldAlert } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { toast } from "sonner";
import { ScamBadge, ScamNotice } from "@/components/trust";
import { Badge, Button, EmptyState, Field, Input, KV, Modal, Notice, PageHeader, Pagination, Panel, Query, Select, StatusBadge, Tabs, Textarea, Toggle } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const AGENCY = ["agency_admin", "recruiter", "super_admin"];
type DraftForm = { id?: string; to_addr: string; cc_addr: string; subject: string; body: string; account_id: string };
const EMPTY_DRAFT: DraftForm = { to_addr: "", cc_addr: "", subject: "", body: "", account_id: "" };

function Accounts({ status }: { status: any }) {
  const accts = useApi<any[]>("/email/accounts");
  const [disc, setDisc] = useState<any>(null);
  const [purge, setPurge] = useState(false);
  const connect = async (allow_send: boolean) => {
    try {
      const r = await api.get<{ auth_url: string }>("/email/oauth/google/start", { allow_send });
      window.location.href = r.auth_url;
    } catch (e: any) { toast.error(e.message); }
  };
  const sync = useAction((id: string) => api.post(`/email/accounts/${id}/sync`), { invalidate: ["/email/accounts"], success: (r: any) => (r.queued ? "Sync queued." : "A sync is already running.") });
  const disconnect = useAction(() => api.del(`/email/accounts/${disc.id}${purge ? "?purge=true" : ""}`), {
    invalidate: ["/email/accounts", "/email/messages"], success: (r: any) => `Disconnected. ${r.note ?? ""}`, onSuccess: () => setDisc(null),
  });
  const real = (accts.data ?? []).filter((a) => a.provider !== "manual");
  return (
    <Panel title="Connected mailboxes" description="Read-only access by default. Sending needs a separate permission, and every email still needs your approval." actions={status.gmail_configured && <>
      <Button size="sm" icon={<Mail className="size-3.5" />} onClick={() => connect(false)}>Connect Gmail</Button>
      <Button size="sm" variant="ghost" onClick={() => connect(true)}>…with send permission</Button>
    </>}>
      {!status.gmail_configured && <p className="mb-2 text-sm text-ink-3">Gmail connection isn&apos;t available on this server yet. You can still paste emails in for the agent to classify.</p>}
      {real.length ? (
        <ul className="divide-y divide-line">
          {real.map((a) => (
            <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
              <div><div className="text-sm font-medium text-ink">{a.email}</div><div className="text-xs text-ink-3">{a.allow_send ? "Read + send" : "Read only"} · last sync {a.last_sync_at ? timeAgo(a.last_sync_at) : "never"}</div></div>
              <div className="flex items-center gap-1">
                <StatusBadge status={a.status} />
                {a.status === "connected" && <Button size="sm" variant="ghost" icon={<RefreshCw className="size-3.5" />} loading={sync.isPending && sync.variables === a.id} onClick={() => sync.mutate(a.id)}>Sync</Button>}
                <Button size="sm" variant="ghost" onClick={() => { setPurge(false); setDisc(a); }}>Disconnect</Button>
              </div>
            </li>
          ))}
        </ul>
      ) : status.gmail_configured ? <p className="text-sm text-ink-3">No mailbox connected.</p> : null}
      <Modal open={!!disc} onClose={() => setDisc(null)} title={`Disconnect ${disc?.email ?? ""}?`} footer={<><Button onClick={() => setDisc(null)}>Cancel</Button><Button variant="danger" loading={disconnect.isPending} onClick={() => disconnect.mutate()}>Disconnect</Button></>}>
        <p className="mb-3 text-sm text-ink-2">TalentPilot deletes its stored tokens immediately. You can also remove access from your Google account&apos;s security settings.</p>
        <Toggle label="Also delete synced messages" hint="Removes the account and every email imported from it." checked={purge} onChange={setPurge} />
      </Modal>
    </Panel>
  );
}

function MessageView({ id, onClose, onDraft }: { id: string; onClose: () => void; onDraft: () => void }) {
  const { user } = useAuth();
  const router = useRouter();
  const q = useApi<any>(`/email/messages/${id}`);
  const reply = useAction(() => api.post(`/email/messages/${id}/draft-reply`), { invalidate: ["/email/drafts"], success: "Reply drafted — review it under Drafts before sending.", onSuccess: onDraft });
  const toReq = useAction(() => api.post(`/email/messages/${id}/to-requirement`), {
    success: "Requirement created as a draft.", onSuccess: (r: any) => router.push(`/agency/requirements/${r.id}`),
  });
  const m = q.data;
  return (
    <Modal open onClose={onClose} wide title={m?.subject || "Message"} footer={m && <>
      {AGENCY.includes(user?.role ?? "") && m.category === "new_opportunity" && <Button loading={toReq.isPending} onClick={() => toReq.mutate()}>Create requirement</Button>}
      <Button variant="primary" icon={<PenLine className="size-4" />} loading={reply.isPending} onClick={() => reply.mutate()}>Draft reply</Button>
    </>}>
      <Query q={q}>
        {(m) => (
          <div className="space-y-4 text-sm">
            <KV rows={[["From", m.from_addr], ["Received", fmtDate(m.received_at, true)], ["Category", <span key="c" className="inline-flex items-center gap-2"><Badge tone="accent">{humanize(m.category)}</Badge><span className="num text-xs text-ink-3">{Math.round(m.confidence * 100)}% confidence</span></span>]]} />
            {m.injection_flags?.length > 0 && (
              <Notice tone="bad" title="This email contains instructions aimed at AI systems">
                The agent ignored them and treated the email as data only. Be cautious with any links or requests in it.
              </Notice>
            )}
            <ScamNotice check={m.scam_check} what="email" />
            {m.summary && <div className="rounded-md bg-surface-2 p-3 text-ink-2"><div className="mb-1 text-xs font-medium text-ink-3">Agent summary</div>{m.summary}</div>}
            {m.extracted && Object.keys(m.extracted).filter((k) => k !== "requirement").length > 0 && (
              <KV rows={Object.entries(m.extracted).filter(([k, v]) => k !== "requirement" && v != null && v !== "").map(([k, v]) => [humanize(k), Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : String(v)])} />
            )}
            <div className="prose-plain max-h-96 overflow-auto rounded-md border border-line p-3 text-ink">{m.body_text || m.snippet}</div>
            {m.thread?.length > 1 && <div className="text-xs text-ink-3">{m.thread.length} messages in this thread</div>}
          </div>
        )}
      </Query>
    </Modal>
  );
}

function Messages({ status, onDraft }: { status: any; onDraft: () => void }) {
  const [f, setF] = useState({ category: "", q: "", recruitment_only: true, page: 1 });
  const [open, setOpen] = useState<string | null>(null);
  const [imp, setImp] = useState<{ open: boolean; from_addr: string; subject: string; body: string }>({ open: false, from_addr: "", subject: "", body: "" });
  const q = useApi<Paged<any> & { counts: Record<string, number> }>("/email/messages", { ...f, category: f.category || undefined, q: f.q || undefined });
  const doImport = useAction(() => api.post("/email/messages/import", { from_addr: imp.from_addr, subject: imp.subject, body: imp.body }), {
    invalidate: ["/email/messages"], success: (r: any) => `Classified as “${humanize(r.category)}”.`, onSuccess: (r: any) => { setImp({ open: false, from_addr: "", subject: "", body: "" }); setOpen(r.id); },
  });
  const cats = Object.entries(status.categories as Record<string, string>);
  return (
    <>
      <div className="mb-3 flex flex-wrap items-end gap-2">
        <Field label="Category" className="w-56"><Select value={f.category} onChange={(e) => setF({ ...f, category: e.target.value, page: 1 })} options={[{ value: "", label: "All categories" }, ...cats.map(([v, l]) => ({ value: v, label: `${l}${q.data?.counts?.[v] ? ` (${q.data.counts[v]})` : ""}` }))]} /></Field>
        <Field label="Search" className="min-w-48 flex-1"><Input placeholder="Subject or sender" value={f.q} onChange={(e) => setF({ ...f, q: e.target.value, page: 1 })} /></Field>
        <label className="flex h-9 items-center gap-2 text-sm text-ink-2"><input type="checkbox" checked={f.recruitment_only} onChange={(e) => setF({ ...f, recruitment_only: e.target.checked, page: 1 })} /> Recruitment only</label>
        <Button icon={<ClipboardPaste className="size-4" />} onClick={() => setImp({ ...imp, open: true })}>Paste an email</Button>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.items.length && <EmptyState title="No emails" action={<Button onClick={() => setImp({ ...imp, open: true })}>Paste an email</Button>}>Connect a mailbox, or paste an email for the Email Intelligence agent to classify.</EmptyState>}>
          {(d) => (
            <>
              <ul className="divide-y divide-line">
                {d.items.map((m) => (
                  <li key={m.id}>
                    <button type="button" onClick={() => setOpen(m.id)} className={`grid w-full grid-cols-[1fr_auto] gap-x-4 px-4 py-2.5 text-left hover:bg-surface-2/60 ${m.is_read ? "" : "bg-accent-soft/30"}`}>
                      <span className={`truncate text-sm ${m.is_read ? "text-ink-2" : "font-semibold text-ink"}`}>{m.subject || "(no subject)"}</span>
                      <span className="text-xs whitespace-nowrap text-ink-3">{timeAgo(m.received_at)}</span>
                      <span className="truncate text-xs text-ink-3">{m.from_addr}{m.summary ? ` — ${m.summary}` : ""}</span>
                      <span className="flex items-center justify-end gap-1">{m.injection_flags?.length > 0 && <ShieldAlert className="size-3.5 text-bad" aria-label="Contains AI-directed instructions" />}<ScamBadge check={m.scam_check} /><Badge>{status.categories[m.category] ?? humanize(m.category)}</Badge></span>
                    </button>
                  </li>
                ))}
              </ul>
              <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={(p) => setF({ ...f, page: p })} /></div>
            </>
          )}
        </Query>
      </Panel>
      {open && <MessageView id={open} onClose={() => setOpen(null)} onDraft={() => { setOpen(null); onDraft(); }} />}
      <Modal open={imp.open} onClose={() => setImp({ ...imp, open: false })} wide title="Paste an email" footer={<><Button onClick={() => setImp({ ...imp, open: false })}>Cancel</Button><Button variant="primary" disabled={!imp.from_addr || !imp.subject || !imp.body} loading={doImport.isPending} onClick={() => doImport.mutate()}>Classify</Button></>}>
        <div className="grid gap-3">
          <p className="text-sm text-ink-3">Useful for forwarded requirements or when Gmail isn&apos;t connected. The content is treated as untrusted data.</p>
          <Field label="From"><Input value={imp.from_addr} onChange={(e) => setImp({ ...imp, from_addr: e.target.value })} placeholder="Priya Shah <priya@company.com>" /></Field>
          <Field label="Subject"><Input value={imp.subject} onChange={(e) => setImp({ ...imp, subject: e.target.value })} /></Field>
          <Field label="Body"><Textarea className="min-h-48" value={imp.body} onChange={(e) => setImp({ ...imp, body: e.target.value })} /></Field>
        </div>
      </Modal>
    </>
  );
}

function Drafts({ status }: { status: any }) {
  const [filter, setFilter] = useState("pending_approval");
  const q = useApi<any[]>("/email/drafts", { status: filter || undefined });
  const accts = useApi<any[]>("/email/accounts");
  const [form, setForm] = useState<DraftForm | null>(null);
  const [confirm, setConfirm] = useState<any>(null);
  const inv = ["/email/drafts"];
  const save = useAction(() => {
    const body = { to_addr: form!.to_addr, cc_addr: form!.cc_addr || null, subject: form!.subject, body: form!.body, account_id: form!.account_id || null };
    return form!.id ? api.patch(`/email/drafts/${form!.id}`, body) : api.post("/email/drafts", body);
  }, { invalidate: inv, success: "Draft saved — it needs approval before sending.", onSuccess: () => setForm(null) });
  const approve = useAction((id: string) => api.post(`/email/drafts/${id}/approve`), {
    invalidate: inv,
    success: (r: any) => ({ sent: "Approved and sent.", not_configured: "Approved, but not sent: outbound email isn't configured on this server.", failed: `Approved, but sending failed: ${r.result?.error ?? r.error ?? "unknown error"}`, cancelled: "Not sent — a candidate's consent is no longer active." } as any)[r.result?.status ?? r.status] ?? `Status: ${humanize(r.status)}`,
    onSuccess: () => setConfirm(null),
  });
  const cancel = useAction((id: string) => api.post(`/email/drafts/${id}/cancel`), { invalidate: inv, success: "Draft cancelled." });
  const sendable = (accts.data ?? []).filter((a) => a.allow_send && a.status === "connected");

  return (
    <>
      {!status.smtp_configured && !sendable.length && <div className="mb-3"><Notice tone="info" title="Outbound email isn't configured">You can draft and approve emails, but they won&apos;t be delivered until SMTP is set up or a Gmail account with send permission is connected.</Notice></div>}
      <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
        <Field label="Status" className="w-56"><Select value={filter} onChange={(e) => setFilter(e.target.value)} options={[{ value: "", label: "All" }, ...["pending_approval", "sent", "not_configured", "failed", "cancelled"].map((s) => ({ value: s, label: humanize(s) }))]} /></Field>
        <Button variant="primary" icon={<PenLine className="size-4" />} onClick={() => setForm({ ...EMPTY_DRAFT })}>Compose</Button>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.length && <EmptyState title="No drafts">Agents put outgoing emails here for your approval.</EmptyState>}>
          {(d) => (
            <ul className="divide-y divide-line">
              {d.map((x) => {
                const open = ["pending_approval", "failed", "not_configured", "draft"].includes(x.status);
                return (
                  <li key={x.id} className={`px-4 py-3 ${x.status === "pending_approval" ? "border-l-4 border-l-warn" : ""}`}>
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="text-sm font-medium text-ink">{x.subject}</div>
                        <div className="text-xs text-ink-3">To {x.to_addr}{x.cc_addr ? `, cc ${x.cc_addr}` : ""} · {humanize(x.kind)} · {timeAgo(x.created_at)}{x.student_ids?.length ? ` · includes ${x.student_ids.length} candidate${x.student_ids.length > 1 ? "s" : ""}` : ""}</div>
                      </div>
                      <div className="flex items-center gap-1">
                        <StatusBadge status={x.status} />
                        {open && <>
                          <Button size="sm" variant="ghost" onClick={() => setForm({ id: x.id, to_addr: x.to_addr, cc_addr: x.cc_addr ?? "", subject: x.subject, body: x.body, account_id: x.account_id ?? "" })}>Edit</Button>
                          <Button size="sm" variant="ghost" onClick={() => cancel.mutate(x.id)}>Cancel</Button>
                          <Button size="sm" variant="warn" icon={<Send className="size-3.5" />} onClick={() => setConfirm(x)}>Approve & send</Button>
                        </>}
                      </div>
                    </div>
                    <p className="mt-1 line-clamp-2 text-sm text-ink-2">{x.body}</p>
                    {x.error && <p className="mt-1 text-xs text-bad">{x.error}</p>}
                    {x.sent_at && <p className="mt-1 text-xs text-ink-3">Sent {fmtDate(x.sent_at, true)} via {x.send_via}</p>}
                  </li>
                );
              })}
            </ul>
          )}
        </Query>
      </Panel>

      <Modal open={!!form} onClose={() => setForm(null)} wide title={form?.id ? "Edit draft" : "New email"} footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!form?.to_addr || !form?.subject || !form?.body} loading={save.isPending} onClick={() => save.mutate()}>Save draft</Button></>}>
        {form && (
          <div className="grid gap-3">
            {form.id && <p className="text-xs text-ink-3">Editing resets approval — you&apos;ll approve it again before it&apos;s sent.</p>}
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="To"><Input value={form.to_addr} onChange={(e) => setForm({ ...form, to_addr: e.target.value })} /></Field>
              <Field label="Cc"><Input value={form.cc_addr} onChange={(e) => setForm({ ...form, cc_addr: e.target.value })} /></Field>
            </div>
            {sendable.length > 0 && <Field label="Send from"><Select value={form.account_id} onChange={(e) => setForm({ ...form, account_id: e.target.value })} options={[{ value: "", label: status.smtp_configured ? "Platform email (SMTP)" : "Default" }, ...sendable.map((a) => ({ value: a.id, label: a.email }))]} /></Field>}
            <Field label="Subject"><Input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} /></Field>
            <Field label="Message"><Textarea className="min-h-64" value={form.body} onChange={(e) => setForm({ ...form, body: e.target.value })} /></Field>
          </div>
        )}
      </Modal>
      <Modal open={!!confirm} onClose={() => setConfirm(null)} wide title="Approve and send this email?" footer={<><Button onClick={() => setConfirm(null)}>Not yet</Button><Button variant="warn" loading={approve.isPending} onClick={() => approve.mutate(confirm.id)}>Approve & send</Button></>}>
        {confirm && (
          <div className="space-y-3 text-sm">
            <KV rows={[["To", confirm.to_addr], ["Cc", confirm.cc_addr || "—"], ["Subject", confirm.subject]]} />
            <div className="prose-plain max-h-72 overflow-auto rounded-md border border-line p-3 text-ink">{confirm.body}</div>
            {confirm.student_ids?.length > 0 && <Notice tone="warn" title={`Includes information about ${confirm.student_ids.length} candidate(s)`}>Consent is re-checked at send time; the email is blocked if any candidate has revoked it.</Notice>}
          </div>
        )}
      </Modal>
    </>
  );
}

function InboxInner() {
  const sp = useSearchParams();
  const router = useRouter();
  const status = useApi<any>("/email/status");
  const [tab, setTab] = useState<"messages" | "drafts">(sp.get("tab") === "drafts" ? "drafts" : "messages");
  useEffect(() => {
    const g = sp.get("gmail");
    if (!g) return;
    if (g === "connected") toast.success("Gmail connected — importing the last 30 days of recruitment email.");
    else toast.error(g === "expired" ? "The Google sign-in took too long. Try connecting again." : "Gmail connection failed or was cancelled.");
    router.replace("/inbox");
  }, [sp, router]);
  return (
    <>
      <PageHeader title="Inbox" description="Recruitment email classified by the Email Intelligence agent. Nothing is sent without your approval." />
      <Query q={status}>
        {(s) => (
          <div className="space-y-6">
            {s.notes?.length > 0 && <Notice tone="info" title="Some email features need server configuration"><ul className="list-disc pl-4">{s.notes.map((n: string) => <li key={n}>{n}</li>)}</ul></Notice>}
            <Accounts status={s} />
            <div>
              <Tabs value={tab} onChange={setTab} tabs={[{ id: "messages", label: "Messages" }, { id: "drafts", label: "Drafts & approvals" }]} />
              {tab === "messages" ? <Messages status={s} onDraft={() => setTab("drafts")} /> : <Drafts status={s} />}
            </div>
          </div>
        )}
      </Query>
    </>
  );
}

export default function InboxPage() {
  return <Suspense><InboxInner /></Suspense>;
}
