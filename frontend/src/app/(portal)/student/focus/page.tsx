"use client";

import { CheckCircle2, Circle, Copy, Plus, Smartphone, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Badge, Button, Checkbox, EmptyState, Field, Input, PageHeader, Panel, Query, Select, Table, Td, Th, Toggle } from "@/components/ui";
import { api } from "@/lib/api";
import { fmtDate, timeAgo } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

type Win = { days: number[]; start: string; end: string };
type Plan = {
  enabled: boolean; timezone: string; windows: Win[]; require_plan_tasks: boolean; min_dsa_problems: number;
  min_study_minutes: number; emergency_minutes: number; allowed_apps: { package: string; label: string }[];
};
type Item = { key: string; label: string; done: boolean; detail: string; tasks?: { title: string; minutes: number; done: boolean }[] };
type Status = {
  date: string; timezone: string; enabled: boolean; in_window: boolean; window: { start: string; end: string } | null;
  next_window_start: string | null; progress_available: boolean; items: Item[]; complete: boolean; locked: boolean;
};
type Overview = {
  plan: Plan; saved: boolean; status: Status;
  devices: { id: string; label: string; created_at: string; last_seen_at: string | null; blocking_active: boolean | null; app_version: string | null; expired: boolean }[];
  events: { id: string; kind: string; reason: string | null; minutes: number | null; detail: any; occurred_at: string; device: string | null }[];
};

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const hm = (iso: string) => iso.slice(11, 16);
/** End of a window: midnight at the end of the day reads as 24:00, not 00:00. */
const hmEnd = (start: string, end: string) => (end.slice(0, 10) !== start.slice(0, 10) && hm(end) === "00:00" ? "24:00" : hm(end));

export default function FocusPage() {
  const q = useApi<Overview>("/focus", undefined, { refetchInterval: 60_000 } as any);
  return (
    <>
      <PageHeader
        title="Focus mode"
        description="Pick your prep hours and the two or three apps you need. During those hours your phone blocks everything else until today's prep is done. You set the rules, and you can always unlock in an emergency; every unlock is logged here."
      />
      <Query q={q}>
        {(d) => (
          <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,420px)]">
            <div className="space-y-6">
              <Today s={d.status} saved={d.saved} />
              <Rules plan={d.plan} />
              <History events={d.events} />
            </div>
            <div className="space-y-6">
              <Phones devices={d.devices} />
              <AllowedApps apps={d.plan.allowed_apps} />
            </div>
          </div>
        )}
      </Query>
    </>
  );
}

function Today({ s, saved }: { s: Status; saved: boolean }) {
  const state = !saved || !s.enabled
    ? <Badge>Off</Badge>
    : s.complete ? <Badge tone="ok">Today&apos;s prep done, phone unlocked</Badge>
    : s.locked ? <Badge tone="warn">Prep window now, other apps blocked</Badge>
    : <Badge tone="info">Outside prep hours</Badge>;
  return (
    <Panel title="Today" actions={state}
      description={s.window ? `Prep window ${hm(s.window.start)}–${hmEnd(s.window.start, s.window.end)} (${s.timezone})`
        : s.next_window_start ? `Next prep window: ${fmtDate(s.next_window_start)} at ${hm(s.next_window_start)} (${s.timezone})` : undefined}>
      {s.items.length === 0 ? <p className="text-sm text-ink-3">Choose what unlocks your phone below.</p> : (
        <ul className="divide-y divide-line">
          {s.items.map((i) => (
            <li key={i.key} className="py-2.5">
              <div className="flex items-start gap-3">
                {i.done ? <CheckCircle2 className="mt-0.5 size-4 shrink-0 text-ok" aria-label="Done" /> : <Circle className="mt-0.5 size-4 shrink-0 text-ink-3" aria-label="Not done" />}
                <div className="min-w-0 flex-1">
                  <div className="text-sm text-ink">{i.label}</div>
                  <div className="text-xs text-ink-3">{i.detail}</div>
                  {i.tasks && i.tasks.length > 0 && (
                    <ul className="mt-1.5 space-y-0.5">
                      {i.tasks.map((t, n) => (
                        <li key={n} className={`text-xs ${t.done ? "text-ink-3 line-through" : "text-ink-2"}`}>{t.title} <span className="num text-ink-3">· {t.minutes} min</span></li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        <Link href="/student/interview-prep"><Button size="sm">Open practice area</Button></Link>
      </div>
      {!s.progress_available && s.items.length > 0 && (
        <p className="mt-3 text-xs text-ink-3">Progress comes from the practice area. Until it can be checked, nothing counts as done; the emergency unlock on your phone still works.</p>
      )}
    </Panel>
  );
}

function Rules({ plan }: { plan: Plan }) {
  const [f, setF] = useState<Plan>(plan);
  useEffect(() => setF(plan), [plan]);
  const [tz, setTz] = useState(plan.timezone);
  useEffect(() => {
    try { setTz(Intl.DateTimeFormat().resolvedOptions().timeZone || plan.timezone); } catch { /* keep saved zone */ }
  }, [plan.timezone]);
  const save = useAction(() => api.put("/focus/plan", {
    enabled: f.enabled, timezone: tz, windows: f.windows, require_plan_tasks: f.require_plan_tasks,
    min_dsa_problems: Number(f.min_dsa_problems) || 0, min_study_minutes: Number(f.min_study_minutes) || 0, emergency_minutes: Number(f.emergency_minutes),
  }), { invalidate: ["/focus"], success: "Focus rules saved. Your phone picks them up within a few minutes." });

  const setWin = (i: number, w: Partial<Win>) => setF({ ...f, windows: f.windows.map((x, n) => (n === i ? { ...x, ...w } : x)) });
  const toggleDay = (i: number, d: number) => {
    const days = f.windows[i].days.includes(d) ? f.windows[i].days.filter((x) => x !== d) : [...f.windows[i].days, d].sort();
    setWin(i, { days });
  };
  const nothingUnlocks = !f.require_plan_tasks && !Number(f.min_dsa_problems) && !Number(f.min_study_minutes);

  return (
    <Panel title="Your rules" description="Times are in your time zone. A window can't cross midnight; add two windows if you study late.">
      <div className="space-y-5">
        <Toggle checked={f.enabled} onChange={(v) => setF({ ...f, enabled: v })} label="Block other apps during prep windows"
          hint="Turn this off any time. The phone keeps working normally while it's off." />

        <Field label="Prep windows" group>
          <div className="space-y-2">
            {f.windows.map((w, i) => (
              <div key={i} className="flex flex-wrap items-center gap-2 rounded-md border border-line p-2">
                <div className="flex gap-1" role="group" aria-label={`Days for window ${i + 1}`}>
                  {DAYS.map((name, d) => (
                    <button key={d} type="button" aria-pressed={w.days.includes(d)} onClick={() => toggleDay(i, d)}
                      className={`h-7 w-10 rounded border text-xs ${w.days.includes(d) ? "border-accent bg-accent text-white" : "border-line text-ink-2 hover:bg-surface-2"}`}>
                      {name}
                    </button>
                  ))}
                </div>
                <Input type="time" aria-label="Start" className="w-28" value={w.start} onChange={(e) => setWin(i, { start: e.target.value })} />
                <span className="text-ink-3">to</span>
                <Input type="time" aria-label="End" className="w-28" value={w.end === "24:00" ? "23:59" : w.end}
                  onChange={(e) => setWin(i, { end: e.target.value === "23:59" ? "24:00" : e.target.value })} />
                <Button size="sm" variant="ghost" icon={<Trash2 className="size-4" />} aria-label="Remove window"
                  onClick={() => setF({ ...f, windows: f.windows.filter((_, n) => n !== i) })} />
              </div>
            ))}
            {f.windows.length < 8 && (
              <Button size="sm" icon={<Plus className="size-4" />} onClick={() => setF({ ...f, windows: [...f.windows, { days: [0, 1, 2, 3, 4], start: "18:00", end: "20:00" }] })}>
                Add window
              </Button>
            )}
          </div>
        </Field>

        <Field label="What unlocks your phone for the rest of the day" group
          error={nothingUnlocks ? "Choose at least one." : undefined}
          hint="Counted from the practice area (InterviewForge). All checked items must be done.">
          <div className="space-y-2">
            <Checkbox checked={f.require_plan_tasks} onChange={(v) => setF({ ...f, require_plan_tasks: v })} label="Finish today's study-plan tasks" />
            <div className="flex items-center gap-2 text-sm text-ink-2">
              <span>Solve at least</span>
              <Input type="number" min={0} max={20} className="w-20" aria-label="DSA problems per day" value={f.min_dsa_problems}
                onChange={(e) => setF({ ...f, min_dsa_problems: Math.max(0, Math.min(20, Number(e.target.value))) })} />
              <span>DSA problems</span>
            </div>
            <div className="flex items-center gap-2 text-sm text-ink-2">
              <span>Practise for at least</span>
              <Input type="number" min={0} max={600} step={15} className="w-20" aria-label="Practice minutes per day" value={f.min_study_minutes}
                onChange={(e) => setF({ ...f, min_study_minutes: Math.max(0, Math.min(600, Number(e.target.value))) })} />
              <span>minutes (0 = not required)</span>
            </div>
          </div>
        </Field>

        <Field label="Emergency unlock lasts" hint="Always available on the phone. You type a reason, and it's logged below.">
          <Select className="w-40" value={String(f.emergency_minutes)} onChange={(e) => setF({ ...f, emergency_minutes: Number(e.target.value) })}
            options={[5, 10, 15, 30, 60].map((m) => ({ value: String(m), label: `${m} minutes` }))} />
        </Field>

        <div className="flex items-center justify-between gap-3 border-t border-line pt-4">
          <span className="text-xs text-ink-3">Time zone: {tz}</span>
          <Button variant="primary" loading={save.isPending} disabled={nothingUnlocks} onClick={() => save.mutate(undefined)}>Save rules</Button>
        </div>
      </div>
    </Panel>
  );
}

function Phones({ devices }: { devices: Overview["devices"] }) {
  const [code, setCode] = useState<{ code: string; until: number } | null>(null);
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!code) return;
    const t = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(t);
  }, [code]);
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 60_000); // keeps "not checking in" current
    return () => clearInterval(t);
  }, []);
  const create = useAction(() => api.post<{ code: string; expires_in: number }>("/focus/pairing-code"), {
    onSuccess: (r: any) => { setCode({ code: r.code, until: Date.now() + r.expires_in * 1000 }); setNow(Date.now()); },
  });
  const revoke = useAction((id: string) => api.del(`/focus/devices/${id}`), { invalidate: ["/focus"], success: "Phone disconnected." });
  const [origin, setOrigin] = useState("");
  useEffect(() => setOrigin(window.location.origin), []);
  const left = code ? Math.max(0, Math.round((code.until - now) / 1000)) : 0;

  return (
    <Panel title="Your phone" description="The TalentPilot Focus app for Android does the blocking. Pairing codes work once and expire after 10 minutes.">
      <div className="space-y-4">
        {code && left > 0 ? (
          <div className="flex flex-wrap items-center gap-3">
            <span className="num rounded-md border border-line bg-surface-2 px-3 py-1.5 text-lg tracking-widest text-ink" aria-label="Pairing code">{code.code}</span>
            <Button size="sm" icon={<Copy className="size-4" />} onClick={() => navigator.clipboard.writeText(code.code).then(() => toast.success("Copied."))}>Copy</Button>
            <span className="num text-xs text-ink-3">expires in {Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span>
          </div>
        ) : (
          <Button variant="primary" icon={<Smartphone className="size-4" />} loading={create.isPending} onClick={() => create.mutate(undefined)}>Create pairing code</Button>
        )}
        <p className="text-xs text-ink-3">A phone checks in every few minutes while blocking is on. If it stops checking in, blocking was probably switched off, the app was removed or the phone is offline.</p>
        <p className="text-xs text-ink-3">In the app, enter this TalentPilot address{origin ? ` (${origin})` : ""} and the code. Then switch on &ldquo;TalentPilot Focus&rdquo; in Android Settings → Accessibility, so the app can see which app is open.</p>

        {devices.length === 0 ? <EmptyState title="No phone connected" /> : (
          <ul className="divide-y divide-line border-t border-line">
            {devices.map((x) => (
              <li key={x.id} className="flex items-start justify-between gap-3 py-3">
                <div className="min-w-0">
                  <div className="text-sm text-ink">{x.label}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink-3">
                    {x.expired ? <Badge tone="warn">Expired</Badge>
                      : x.last_seen_at && now - new Date(x.last_seen_at).getTime() > 30 * 60_000 ? <Badge tone="warn">Not checking in</Badge>
                      : x.blocking_active === true ? <Badge tone="ok">Blocking on</Badge>
                      : x.blocking_active === false ? <Badge tone="warn">Blocking switched off</Badge> : <Badge>Not checked in yet</Badge>}
                    <span>{x.last_seen_at ? `checked in ${timeAgo(x.last_seen_at)}` : "never checked in"}</span>
                    {x.app_version && <span className="num">v{x.app_version}</span>}
                  </div>
                </div>
                <Button size="sm" variant="ghost" icon={<Trash2 className="size-4" />} loading={revoke.isPending} onClick={() => revoke.mutate(x.id)}>Disconnect</Button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Panel>
  );
}

function AllowedApps({ apps }: { apps: Plan["allowed_apps"] }) {
  return (
    <Panel title="Allowed during prep" description="Chosen in the phone app, since only the phone knows what's installed. Two or three is the point.">
      {apps.length === 0 ? <p className="text-sm text-ink-3">None chosen yet.</p> : (
        <ul className="space-y-1">{apps.map((a) => <li key={a.package} className="text-sm text-ink">{a.label} <span className="num text-xs text-ink-3">{a.package}</span></li>)}</ul>
      )}
      <p className="mt-3 text-xs text-ink-3">Always available, whatever you choose: phone calls and emergency calling, the home screen, Android Settings, the keyboard, and the Focus app itself.</p>
    </Panel>
  );
}

const KIND: Record<string, { label: string; tone?: "ok" | "warn" | "bad" | "info" }> = {
  emergency_unlock: { label: "Emergency unlock", tone: "warn" },
  protection_off: { label: "Blocking switched off on phone", tone: "bad" },
  protection_on: { label: "Blocking switched on", tone: "ok" },
  settings_changed: { label: "Rules changed" },
  allowed_apps_changed: { label: "Allowed apps changed" },
  phone_connected: { label: "Phone connected", tone: "info" },
  phone_disconnected: { label: "Phone disconnected" },
};

function History({ events }: { events: Overview["events"] }) {
  return (
    <Panel title="History" description="Only you can see this." flush>
      {events.length === 0 ? <div className="p-4"><EmptyState title="Nothing yet" /></div> : (
        <Table>
          <thead><tr><Th>When</Th><Th>What</Th><Th>Details</Th></tr></thead>
          <tbody>{events.map((e) => {
            const k = KIND[e.kind] ?? { label: e.kind };
            const details = e.kind === "emergency_unlock" ? `${e.minutes} min · “${e.reason}”`
              : e.kind === "settings_changed" ? `${(e.detail?.changed ?? []).join(", ").replaceAll("_", " ")}${e.detail?.during_window ? " (during a prep window)" : ""}`
              : e.kind === "allowed_apps_changed" ? (e.detail?.apps ?? []).join(", ") || "none"
              : e.device ?? e.detail?.label ?? "";
            return (
              <tr key={e.id}>
                <Td className="whitespace-nowrap text-ink-3">{fmtDate(e.occurred_at)} {new Date(e.occurred_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</Td>
                <Td>{k.tone ? <Badge tone={k.tone}>{k.label}</Badge> : k.label}</Td>
                <Td className="text-ink-2">{details}</Td>
              </tr>
            );
          })}</tbody>
        </Table>
      )}
    </Panel>
  );
}
