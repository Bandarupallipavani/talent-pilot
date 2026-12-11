"use client";

import { Copy, ExternalLink, LogIn, Mail, Send, Trash2, UserPlus, Users } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { toast } from "sonner";
import {
  Badge, Button, Checkbox, EmptyState, Field, FileButton, Input, Modal, Notice, PageHeader, Pagination, Panel, Query, Spinner, StatusBadge,
  Table, Tabs, Td, Textarea, Th,
} from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

type Tab = "opportunities" | "requests" | "network";

/* ------------------------------------------------------------------ connect + import */
function NetworkSetup({ total, onImported }: { total: number; onImported: () => void }) {
  const conn = useApi<any>("/connections");
  const li = conn.data?.linkedin;
  const start = useAction(() => api.get<{ auth_url: string }>("/connections/linkedin/start", { return_to: "/student/referrals" }), {
    onSuccess: (r) => { window.location.href = r.auth_url; },
  });
  const disconnect = useAction(() => api.del("/connections/linkedin"), { invalidate: ["/connections"], success: "LinkedIn disconnected." });
  const upload = useAction((f: File) => api.upload("/network/import", f), {
    invalidate: ["/network/contacts", "/referrals/opportunities"],
    success: (r) => `Imported: ${r.added} new, ${r.updated} updated${r.skipped ? `, ${r.skipped} rows skipped` : ""}. ${r.total} people in your network.`,
    onSuccess: onImported,
  });

  return (
    <Panel title="Your LinkedIn network" description="Who you already know at the companies you're matched with.">
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-2 text-sm text-ink-2">
          <p className="font-medium text-ink">1. Import your connections</p>
          <ol className="list-decimal space-y-0.5 pl-5">
            <li>On LinkedIn: <strong>Me → Settings &amp; Privacy → Data privacy → Get a copy of your data</strong>.</li>
            <li>Choose <strong>Connections</strong> only and request the archive. LinkedIn emails a download link, usually within minutes.</li>
            <li>Unzip it and upload <code>Connections.csv</code> here. Re-upload any time; people who changed jobs are updated.</li>
          </ol>
          <div className="flex items-center gap-3 pt-1">
            <FileButton accept=".csv,text/csv" loading={upload.isPending} onFile={(f) => upload.mutate(f)}>Upload Connections.csv</FileButton>
            <span className="text-xs text-ink-3">{total ? `${total.toLocaleString()} people imported` : "Nothing imported yet"}</span>
          </div>
          <p className="text-xs text-ink-3">Stored privately for you only, emails encrypted. Never shown to employers or agencies. Delete them all from the My network tab.</p>
        </div>
        <div className="space-y-2 text-sm text-ink-2">
          <p className="font-medium text-ink">2. Optional: confirm your LinkedIn identity</p>
          {li?.account ? (
            <div className="flex items-center gap-3">
              <div className="min-w-0 flex-1"><div className="font-medium text-ink">{li.account.display_name}</div><div className="text-xs text-ink-3">Connected {timeAgo(li.account.connected_at)}</div></div>
              <Button size="sm" variant="ghost" loading={disconnect.isPending} onClick={() => disconnect.mutate()}>Disconnect</Button>
            </div>
          ) : li?.configured ? (
            <Button icon={<LogIn className="size-4" />} loading={start.isPending} onClick={() => start.mutate()}>Sign in with LinkedIn</Button>
          ) : (
            <p className="text-xs text-ink-3">LinkedIn sign-in isn&apos;t configured on this server (needs a LinkedIn app with &ldquo;Sign In with LinkedIn using OpenID Connect&rdquo;). Importing connections works without it.</p>
          )}
          <p className="text-xs text-ink-3">LinkedIn doesn&apos;t let apps read your connections or send messages. So the agent finds the right person and drafts the message, and you send it yourself on LinkedIn, or by email if you have their address.</p>
        </div>
      </div>
    </Panel>
  );
}

/* ------------------------------------------------------------------ suggestions for one job */
function Suggestions({ jobId, onClose, onDrafted }: { jobId: string | null; onClose: () => void; onDrafted: () => void }) {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    setData(null); setErr(null);
    if (jobId) api.post("/referrals/suggest", { job_id: jobId }).then(setData).catch((e) => setErr(e.message));
  }, [jobId]);
  const draft = useAction((v: { contact_id: string; channel: string }) => api.post("/referrals", { job_id: jobId, ...v }), {
    invalidate: ["/referrals", "/referrals/opportunities"], success: "Draft ready. Review it in Requests.", onSuccess: onDrafted,
  });
  return (
    <Modal open={!!jobId} onClose={onClose} wide title={data ? `Who could refer you: ${data.title} at ${data.company}` : "Finding people you know…"}>
      {err ? <Notice tone="bad" title="Couldn't load suggestions">{err}</Notice> : !data ? <Spinner /> : !data.suggestions.length ? (
        <EmptyState title={data.network_imported ? `No one in your network at ${data.company}` : "Import your connections first"}>
          {data.network_imported ? "A referral from someone who doesn't know you rarely helps. Apply directly, or connect with people there first." : "Upload Connections.csv to see who you know."}
        </EmptyState>
      ) : (
        <ul className="divide-y divide-line">
          {data.suggestions.map((s: any) => (
            <li key={s.contact_id} className="flex flex-wrap items-start gap-3 py-3">
              <div className="min-w-0 flex-1">
                <div className="font-medium text-ink">{s.name}{s.profile_url && <a href={s.profile_url} target="_blank" rel="noopener" className="ml-1.5 inline-flex text-ink-3 hover:text-accent" aria-label="LinkedIn profile"><ExternalLink className="size-3.5" /></a>}</div>
                <div className="text-sm text-ink-2">{s.position || "Position not listed"} · {s.company}</div>
                {s.reasons.length > 0 && <div className="mt-1 flex flex-wrap gap-1">{s.reasons.map((r: string) => <Badge key={r} tone="accent">{r}</Badge>)}</div>}
                {s.relationship_note && <p className="mt-1 text-xs text-ink-3">Your note: {s.relationship_note}</p>}
              </div>
              {s.request_id ? <StatusBadge status={s.request_status} /> : (
                <div className="flex gap-2">
                  <Button size="sm" variant="primary" icon={<Send className="size-4" />} loading={draft.isPending && draft.variables?.contact_id === s.contact_id && draft.variables?.channel === "linkedin"} onClick={() => draft.mutate({ contact_id: s.contact_id, channel: "linkedin" })}>Draft LinkedIn message</Button>
                  {s.has_email && <Button size="sm" icon={<Mail className="size-4" />} loading={draft.isPending && draft.variables?.contact_id === s.contact_id && draft.variables?.channel === "email"} onClick={() => draft.mutate({ contact_id: s.contact_id, channel: "email" })}>Draft email</Button>}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {data?.suggestions?.length > 0 && <p className="mt-2 text-xs text-ink-3">Ranked by how close their role is to this job (same team family, recruiters, seniority). The draft uses only facts from your profile. Nothing is sent until you approve it.</p>}
    </Modal>
  );
}

/* ------------------------------------------------------------------ opportunities */
function Opportunities({ onFind }: { onFind: (jobId: string) => void }) {
  const q = useApi<any>("/referrals/opportunities");
  return (
    <Panel flush>
      <Query q={q} empty={(d) => !d.items.length && (
        <EmptyState title={d.network_imported ? "None of your matched jobs are at companies where you know someone" : "Import your LinkedIn connections to find referral opportunities"}>
          {d.network_imported ? "New matches are checked automatically. You can also open any job and use Find a referral." : "Then this lists your matched jobs at companies where you have a connection."}
        </EmptyState>)}>
        {(d) => (
          <Table>
            <thead><tr><Th>Job</Th><Th className="text-right">Match</Th><Th className="text-right">People you know</Th><Th /></tr></thead>
            <tbody>
              {d.items.map((o: any) => (
                <tr key={o.job_id} className="hover:bg-surface-2/50">
                  <Td><Link href={`/student/jobs/${o.job_id}`} className="font-medium text-ink hover:text-accent hover:underline">{o.title}</Link><div className="text-xs text-ink-3">{o.company}{o.location ? ` · ${o.location}` : ""}</div></Td>
                  <Td className="num text-right">{o.match}</Td>
                  <Td className="num text-right">{o.contacts}</Td>
                  <Td className="text-right">{o.has_request ? <Badge tone="info">Request started</Badge> : <Button size="sm" icon={<Users className="size-4" />} onClick={() => onFind(o.job_id)}>Find a referrer</Button>}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Query>
    </Panel>
  );
}

/* ------------------------------------------------------------------ requests */
function SendOnLinkedIn({ r, onClose }: { r: any; onClose: () => void }) {
  const [copied, setCopied] = useState(false);
  const mark = useAction(() => api.post(`/referrals/${r.id}/status`, { status: "sent" }), { invalidate: ["/referrals"], success: "Marked as sent. You'll get a follow-up reminder in a week.", onSuccess: onClose });
  async function copyAndOpen() {
    try { await navigator.clipboard.writeText(r.message); setCopied(true); } catch { toast.error("Couldn't copy. Select the text and copy it yourself."); }
    if (r.contact?.profile_url) window.open(r.contact.profile_url, "_blank", "noopener");
  }
  return (
    <Modal open onClose={onClose} title={`Send to ${r.contact?.full_name} on LinkedIn`} footer={<><Button onClick={onClose}>Later</Button><Button variant="primary" loading={mark.isPending} onClick={() => mark.mutate()}>I&apos;ve sent it</Button></>}>
      <div className="space-y-3 text-sm">
        <p className="text-ink-2">LinkedIn doesn&apos;t allow apps to send messages, so this step is yours. Copy the approved message, open their profile, choose <strong>Message</strong>, paste and send.</p>
        <Textarea readOnly value={r.message} rows={9} className="font-[inherit]" />
        <div className="flex flex-wrap gap-2">
          <Button variant="primary" icon={<Copy className="size-4" />} onClick={copyAndOpen}>{r.contact?.profile_url ? "Copy message & open profile" : "Copy message"}</Button>
          {copied && <span className="self-center text-xs text-ok">Copied</span>}
        </div>
        {!r.contact?.profile_url && <p className="text-xs text-ink-3">There&apos;s no profile link for this person. Search for them on LinkedIn.</p>}
      </div>
    </Modal>
  );
}

function RequestCard({ r, onSend }: { r: any; onSend: (r: any) => void }) {
  const [text, setText] = useState(r.message);
  const [subject, setSubject] = useState(r.subject ?? "");
  useEffect(() => { setText(r.message); setSubject(r.subject ?? ""); }, [r.message, r.subject]);
  const dirty = text !== r.message || subject !== (r.subject ?? "");
  const inv = { invalidate: ["/referrals", "/referrals/opportunities"] };
  const save = useAction(() => api.patch(`/referrals/${r.id}`, { message: text, subject: subject || null }), { ...inv, success: "Saved. Approve it again to send." });
  const approve = useAction(() => api.post(`/referrals/${r.id}/approve`), {
    ...inv, success: (x) => x.next === "email_queued" ? "Approved. The email is queued to send." : null,
    onSuccess: (x) => { if (x.next === "send_on_linkedin") onSend(x.request); },
  });
  const status = useAction((s: string) => api.post(`/referrals/${r.id}/status`, { status: s }), { ...inv, success: "Updated." });
  const follow = useAction(() => api.post(`/referrals/${r.id}/follow-up`), { ...inv, success: "Follow-up drafted. Review and approve it." });
  const del = useAction(() => api.del(`/referrals/${r.id}`), { ...inv, success: "Deleted." });
  const editable = r.status === "draft" || r.status === "approved";

  return (
    <article className="rounded-lg border border-line bg-surface p-4">
      <header className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium text-ink">{r.contact?.full_name ?? "Removed contact"}</span>
            <StatusBadge status={r.status} />
            <Badge>{r.channel === "email" ? "Email" : "LinkedIn"}</Badge>
            {r.follow_up_suggested && <Badge tone="warn">Follow-up due</Badge>}
          </div>
          <div className="text-sm text-ink-2">{r.contact?.position} · for <Link className="hover:underline" href={`/student/jobs/${r.job?.id}`}>{r.job?.title} at {r.job?.company}</Link></div>
          {r.reasons?.length > 0 && <div className="mt-1 text-xs text-ink-3">{r.reasons.join(" · ")}</div>}
        </div>
        <div className="text-right text-xs text-ink-3">{r.sent_at ? `Sent ${fmtDate(r.sent_at)}` : `Drafted ${timeAgo(r.created_at)}`}</div>
      </header>
      {editable ? (
        <div className="mt-3 space-y-2">
          {r.channel === "email" && <Input aria-label="Subject" value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Subject" />}
          <Textarea aria-label="Message" value={text} onChange={(e) => setText(e.target.value)} rows={8} />
          <p className="text-xs text-ink-3">{text.length} characters{r.channel === "linkedin" && text.length > 300 ? ". If you aren't connected yet, LinkedIn invitation notes allow only 300." : ""}</p>
        </div>
      ) : <p className="mt-3 rounded-md bg-surface-2 p-3 text-sm whitespace-pre-wrap text-ink-2">{r.message}</p>}
      {r.email_error && <Notice tone="bad" title="The email didn't send">{r.email_error}</Notice>}
      <footer className="mt-3 flex flex-wrap gap-2">
        {editable && dirty && <Button size="sm" loading={save.isPending} onClick={() => save.mutate()}>Save changes</Button>}
        {r.status === "draft" && !dirty && <Button size="sm" variant="primary" loading={approve.isPending} onClick={() => approve.mutate()}>{r.channel === "email" ? "Approve & send email" : "Approve"}</Button>}
        {r.status === "approved" && r.channel === "linkedin" && <Button size="sm" variant="primary" icon={<Send className="size-4" />} onClick={() => onSend(r)}>Send on LinkedIn</Button>}
        {r.status === "approved" && r.channel === "email" && <span className="self-center text-xs text-ink-3">Email {r.email_status ?? "queued"}…</span>}
        {(r.status === "sent" || r.status === "replied") && <>
          {r.status === "sent" && <Button size="sm" onClick={() => status.mutate("replied")}>They replied</Button>}
          <Button size="sm" onClick={() => status.mutate("referred")}>They referred me</Button>
          <Button size="sm" variant="ghost" onClick={() => status.mutate("declined")}>Declined</Button>
          {r.status === "sent" && r.follow_ups < 1 && <Button size="sm" variant="ghost" loading={follow.isPending} onClick={() => follow.mutate()}>Draft a follow-up</Button>}
        </>}
        {editable && <Button size="sm" variant="ghost" onClick={() => status.mutate("cancelled")}>Cancel</Button>}
        {(r.status === "draft" || r.status === "cancelled") && <Button size="sm" variant="ghost" icon={<Trash2 className="size-4" />} loading={del.isPending} onClick={() => del.mutate()}>Delete</Button>}
      </footer>
    </article>
  );
}

function Requests() {
  const q = useApi<any[]>("/referrals");
  const [sending, setSending] = useState<any>(null);
  return (
    <>
      <Query q={q} empty={(d) => !d.length && <Panel><EmptyState title="No referral requests yet">Pick an opportunity and the agent drafts a message for you to review.</EmptyState></Panel>}>
        {(d) => <div className="space-y-3">{d.map((r) => <RequestCard key={r.id} r={r} onSend={setSending} />)}</div>}
      </Query>
      {sending && <SendOnLinkedIn r={sending} onClose={() => setSending(null)} />}
    </>
  );
}

/* ------------------------------------------------------------------ network */
function AddContact({ open, onClose }: { open: boolean; onClose: () => void }) {
  const [f, setF] = useState({ full_name: "", company: "", position: "", profile_url: "", email: "", relationship_note: "" });
  const add = useAction(() => api.post("/network/contacts", Object.fromEntries(Object.entries(f).map(([k, v]) => [k, v.trim() || null]))), {
    invalidate: ["/network/contacts", "/referrals/opportunities"], success: "Added.", onSuccess: () => { onClose(); setF({ full_name: "", company: "", position: "", profile_url: "", email: "", relationship_note: "" }); },
  });
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  return (
    <Modal open={open} onClose={onClose} title="Add someone you know" footer={<><Button onClick={onClose}>Cancel</Button><Button variant="primary" disabled={!f.full_name.trim()} loading={add.isPending} onClick={() => add.mutate()}>Add</Button></>}>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name"><Input value={f.full_name} onChange={set("full_name")} /></Field>
        <Field label="Company"><Input value={f.company} onChange={set("company")} /></Field>
        <Field label="Position"><Input value={f.position} onChange={set("position")} /></Field>
        <Field label="LinkedIn profile URL"><Input value={f.profile_url} onChange={set("profile_url")} placeholder="https://www.linkedin.com/in/…" /></Field>
        <Field label="Email (optional)"><Input type="email" value={f.email} onChange={set("email")} /></Field>
        <Field label="How you know them" hint="Used in the message, e.g. 'we worked together at Acme'"><Input value={f.relationship_note} onChange={set("relationship_note")} /></Field>
      </div>
    </Modal>
  );
}

function ContactRow({ c }: { c: any }) {
  const [note, setNote] = useState(c.relationship_note ?? "");
  const patch = useAction((b: any) => api.patch(`/network/contacts/${c.id}`, b), { invalidate: ["/network/contacts", "/referrals/opportunities"] });
  const del = useAction(() => api.del(`/network/contacts/${c.id}`), { invalidate: ["/network/contacts", "/referrals/opportunities", "/referrals"], success: "Removed." });
  return (
    <tr className="hover:bg-surface-2/50">
      <Td><div className="font-medium text-ink">{c.profile_url ? <a href={c.profile_url} target="_blank" rel="noopener" className="hover:underline">{c.full_name}</a> : c.full_name}</div><div className="text-xs text-ink-3">{c.position}</div></Td>
      <Td>{c.company ?? "—"}</Td>
      <Td><Input aria-label={`How you know ${c.full_name}`} className="h-8 text-xs" value={note} placeholder="How you know them" onChange={(e) => setNote(e.target.value)} onBlur={() => note !== (c.relationship_note ?? "") && patch.mutate({ relationship_note: note || null })} /></Td>
      <Td><Checkbox label="Don't contact" checked={c.do_not_contact} onChange={(v) => patch.mutate({ do_not_contact: v })} /></Td>
      <Td className="text-right"><Button size="sm" variant="ghost" aria-label={`Remove ${c.full_name}`} icon={<Trash2 className="size-4" />} loading={del.isPending} onClick={() => del.mutate()} /></Td>
    </tr>
  );
}

function Network() {
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [adding, setAdding] = useState(false);
  const [confirmAll, setConfirmAll] = useState(false);
  const q = useApi<any>("/network/contacts", { q: search || undefined, page, size: 50 }, { placeholderData: (p: any) => p } as any);
  const delAll = useAction(() => api.del("/network/contacts"), { invalidate: ["/network/contacts", "/referrals/opportunities", "/referrals"], success: (r) => `Deleted ${r.deleted} contacts.`, onSuccess: () => setConfirmAll(false) });
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <Input aria-label="Search your network" className="max-w-xs" placeholder="Search name, company or role" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        <div className="flex-1" />
        <Button icon={<UserPlus className="size-4" />} onClick={() => setAdding(true)}>Add person</Button>
        <Button variant="ghost" icon={<Trash2 className="size-4" />} disabled={!q.data?.total} onClick={() => setConfirmAll(true)}>Delete all</Button>
      </div>
      <Panel flush>
        <Query q={q} empty={(d) => !d.items.length && <EmptyState title={search ? "No one matches that search" : "Your network is empty"}>{!search && "Upload Connections.csv above, or add people one by one."}</EmptyState>}>
          {(d) => (
            <>
              <Table>
                <thead><tr><Th>Person</Th><Th>Company</Th><Th>How you know them</Th><Th /><Th /></tr></thead>
                <tbody>{d.items.map((c: any) => <ContactRow key={c.id} c={c} />)}</tbody>
              </Table>
              <div className="px-4 pb-3"><Pagination page={page} pages={Math.ceil(d.total / d.size)} total={d.total} onPage={setPage} /></div>
            </>
          )}
        </Query>
      </Panel>
      <AddContact open={adding} onClose={() => setAdding(false)} />
      <Modal open={confirmAll} onClose={() => setConfirmAll(false)} title="Delete your whole network?" footer={<><Button onClick={() => setConfirmAll(false)}>Keep</Button><Button variant="danger" loading={delAll.isPending} onClick={() => delAll.mutate()}>Delete {q.data?.total ?? ""} contacts</Button></>}>
        <p className="text-sm text-ink-2">This permanently removes every imported or added contact, and the referral requests to them. It can&apos;t be undone, but you can import Connections.csv again.</p>
      </Modal>
    </>
  );
}

/* ------------------------------------------------------------------ page */
function ReferralsInner() {
  const sp = useSearchParams();
  const router = useRouter();
  const tab = (["opportunities", "requests", "network"].includes(sp.get("tab") ?? "") ? sp.get("tab") : "opportunities") as Tab;
  const [jobId, setJobId] = useState<string | null>(sp.get("job"));
  const total = useApi<any>("/network/contacts", { size: 1 });
  const reqs = useApi<any[]>("/referrals");
  const due = (reqs.data ?? []).filter((r) => r.status === "draft" || r.follow_up_suggested).length;

  useEffect(() => {
    if (sp.get("connected") === "linkedin") toast.success("LinkedIn connected.");
    if (sp.get("connect_error")) toast.error(sp.get("connect_error") === "linkedin_in_use" ? "That LinkedIn account is linked to another TalentPilot user." : "LinkedIn sign-in didn't complete.");
  }, [sp]);
  const go = (t: Tab) => router.replace(`/student/referrals?tab=${t}`, { scroll: false });

  return (
    <>
      <PageHeader title="Referrals" description="The referral agent finds people you know at companies you match with and drafts a short, honest message from your profile. You review and approve every message, and you send it yourself." />
      <div className="space-y-4">
        <NetworkSetup total={total.data?.total ?? 0} onImported={() => go("opportunities")} />
        <div>
          <Tabs<Tab> value={tab} onChange={go} tabs={[
            { id: "opportunities", label: "Opportunities" },
            { id: "requests", label: <>Requests{due ? <Badge tone="warn" className="ml-1.5">{due}</Badge> : null}</> },
            { id: "network", label: `My network${total.data?.total ? ` (${total.data.total.toLocaleString()})` : ""}` },
          ]} />
          {tab === "opportunities" && <Opportunities onFind={setJobId} />}
          {tab === "requests" && <Requests />}
          {tab === "network" && <Network />}
        </div>
      </div>
      <Suggestions jobId={jobId} onClose={() => setJobId(null)} onDrafted={() => { setJobId(null); go("requests"); }} />
    </>
  );
}

export default function ReferralsPage() {
  return <Suspense fallback={<Spinner />}><ReferralsInner /></Suspense>;
}
