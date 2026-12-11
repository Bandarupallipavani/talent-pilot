"use client";

import { Plus } from "lucide-react";
import { useState } from "react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis } from "recharts";
import { Badge, Button, Field, Input, Modal, PageHeader, Pagination, Panel, Query, Select, Stat, StatStrip, StatusBadge, Table, TagInput, Td, Th, Toggle } from "@/components/ui";
import { api, type Paged } from "@/lib/api";
import { fmtDate, humanize, money } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const EMPTY = { code: "", name: "", audience: "student", price: "0", currency: "INR", interval: "month", ai_credits: "50", features: [] as string[], is_active: true, sort_order: "0", limits: {} as Record<string, number> };
type P = typeof EMPTY & { existing?: boolean };

export default function AdminBilling() {
  const plans = useApi<any[]>("/admin/plans");
  const rev = useApi<any>("/admin/revenue");
  const usage = useApi<any>("/admin/usage", { days: 30 });
  const [subPage, setSubPage] = useState(1);
  const [payPage, setPayPage] = useState(1);
  const subs = useApi<Paged<any>>("/admin/subscriptions", { page: subPage, size: 20 });
  const pays = useApi<Paged<any>>("/admin/payments", { page: payPage, size: 20 });
  const [form, setForm] = useState<P | null>(null);
  const save = useAction(() => api.put("/admin/plans", {
    code: form!.code, name: form!.name, audience: form!.audience, price_minor: Math.round(Number(form!.price) * 100), currency: form!.currency, interval: form!.interval,
    ai_credits: Number(form!.ai_credits) || 0, limits: form!.limits, features: form!.features, is_active: form!.is_active, sort_order: Number(form!.sort_order) || 0,
  }), { invalidate: ["/admin/plans", "/billing/plans"], success: "Plan saved.", onSuccess: () => setForm(null) });

  return (
    <>
      <PageHeader title="Plans & revenue" actions={<Button variant="primary" icon={<Plus className="size-4" />} onClick={() => setForm({ ...EMPTY })}>New plan</Button>} />
      <div className="space-y-6">
        <Query q={rev}>
          {(r) => (
            <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
              <StatStrip>
                <Stat label="MRR (active subscriptions)" value={money(r.mrr_minor)} />
                <Stat label="Paid subscriptions" value={r.by_plan.filter((x: any) => x.mrr_minor > 0).reduce((a: number, x: any) => a + x.subscriptions, 0)} />
                <Stat label="Free subscriptions" value={r.by_plan.filter((x: any) => x.mrr_minor === 0).reduce((a: number, x: any) => a + x.subscriptions, 0)} />
              </StatStrip>
              <Panel title="Collected revenue by month">
                {r.monthly.length ? (
                  <div className="h-36"><ResponsiveContainer><BarChart data={r.monthly.map((m: any) => ({ ...m, amount: m.amount_minor / 100 }))}>
                    <XAxis dataKey="month" tickFormatter={(v) => fmtDate(v).replace(/^\d+ /, "")} tick={{ fontSize: 11, fill: "var(--ink-3)" }} axisLine={false} tickLine={false} />
                    <Tooltip formatter={(v) => money(Number(v) * 100)} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", fontSize: 12 }} />
                    <Bar dataKey="amount" name="Revenue" fill="var(--accent)" radius={[2, 2, 0, 0]} />
                  </BarChart></ResponsiveContainer></div>
                ) : <p className="text-sm text-ink-3">No paid transactions yet.</p>}
              </Panel>
            </div>
          )}
        </Query>

        <Panel title="Plans" flush>
          <Query q={plans}>
            {(d) => (
              <Table>
                <thead><tr><Th>Plan</Th><Th>Audience</Th><Th className="text-right">Price</Th><Th className="text-right">AI credits</Th><Th className="text-right">Active subs</Th><Th>Status</Th><Th /></tr></thead>
                <tbody>{d.map((p) => (
                  <tr key={p.id}>
                    <Td><div className="font-medium text-ink">{p.name}</div><div className="num text-xs text-ink-3">{p.code}</div></Td>
                    <Td>{humanize(p.audience)}</Td>
                    <Td className="num text-right">{p.price_minor ? `${money(p.price_minor, p.currency)}/${p.interval === "year" ? "yr" : "mo"}` : "Free"}</Td>
                    <Td className="num text-right">{p.ai_credits}</Td>
                    <Td className="num text-right">{p.active_subscriptions}</Td>
                    <Td>{p.is_active ? <Badge tone="ok">Active</Badge> : <Badge>Hidden</Badge>}</Td>
                    <Td className="text-right"><Button size="sm" variant="ghost" onClick={() => setForm({ code: p.code, name: p.name, audience: p.audience, price: String(p.price_minor / 100), currency: p.currency, interval: p.interval, ai_credits: String(p.ai_credits), features: p.features, is_active: p.is_active, sort_order: String(p.sort_order), limits: p.limits ?? {}, existing: true })}>Edit</Button></Td>
                  </tr>
                ))}</tbody>
              </Table>
            )}
          </Query>
        </Panel>

        <div className="grid gap-6 xl:grid-cols-2">
          <Panel title="Subscriptions" flush>
            <Query q={subs}>
              {(d) => (
                <>
                  <Table>
                    <thead><tr><Th>Organization</Th><Th>Plan</Th><Th className="text-right">Credits left</Th><Th>Period end</Th><Th>Status</Th></tr></thead>
                    <tbody>{d.items.map((s) => <tr key={s.id}><Td><div className="text-ink">{s.org_name}</div><div className="text-xs text-ink-3">{humanize(s.org_kind ?? "")}</div></Td><Td>{s.plan_name}</Td><Td className="num text-right">{s.credits_remaining}</Td><Td className="text-ink-3">{fmtDate(s.current_period_end)}{s.cancel_at_period_end && <div className="text-xs text-warn">cancels</div>}</Td><Td><StatusBadge status={s.status} /></Td></tr>)}</tbody>
                  </Table>
                  <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={setSubPage} /></div>
                </>
              )}
            </Query>
          </Panel>
          <Panel title="Payments" flush>
            <Query q={pays}>
              {(d) => d.items.length ? (
                <>
                  <Table>
                    <thead><tr><Th>Date</Th><Th>Order</Th><Th className="text-right">Amount</Th><Th>Status</Th></tr></thead>
                    <tbody>{d.items.map((p) => <tr key={p.id}><Td className="text-ink-3">{fmtDate(p.created_at, true)}</Td><Td className="num text-xs">{p.provider_order_id}</Td><Td className="num text-right">{money(p.amount_minor, p.currency)}</Td><Td><StatusBadge status={p.status} /></Td></tr>)}</tbody>
                  </Table>
                  <div className="border-t border-line"><Pagination page={d.page} pages={d.pages} total={d.total} onPage={setPayPage} /></div>
                </>
              ) : <p className="px-4 py-4 text-sm text-ink-3">No payments yet.</p>}
            </Query>
          </Panel>
        </div>

        <Panel title="Usage, last 30 days" flush>
          <Query q={usage}>
            {(u) => (
              <div className="grid gap-px bg-line lg:grid-cols-2">
                <div className="bg-surface"><Table>
                  <thead><tr><Th>Kind</Th><Th className="text-right">Units</Th><Th className="text-right">LLM tokens</Th><Th className="text-right">Credits</Th></tr></thead>
                  <tbody>{u.by_kind.map((k: any) => <tr key={k.kind}><Td>{humanize(k.kind)}</Td><Td className="num text-right">{k.units.toLocaleString()}</Td><Td className="num text-right">{(k.input_tokens + k.output_tokens).toLocaleString()}</Td><Td className="num text-right">{k.credits}</Td></tr>)}</tbody>
                </Table></div>
                <div className="bg-surface"><Table>
                  <thead><tr><Th>Top organizations</Th><Th className="text-right">Units</Th></tr></thead>
                  <tbody>{u.top_orgs.map((o: any) => <tr key={o.org}><Td>{o.org}</Td><Td className="num text-right">{o.units.toLocaleString()}</Td></tr>)}</tbody>
                </Table></div>
              </div>
            )}
          </Query>
        </Panel>
      </div>

      <Modal open={!!form} onClose={() => setForm(null)} title={form?.existing ? `Edit ${form.name}` : "New plan"} footer={<><Button onClick={() => setForm(null)}>Cancel</Button><Button variant="primary" disabled={!/^[a-z0-9_]{2,60}$/.test(form?.code ?? "") || !form?.name} loading={save.isPending} onClick={() => save.mutate()}>Save</Button></>}>
        {form && (
          <div className="grid gap-3">
            <div className="grid grid-cols-2 gap-3">
              <Field label="Code" hint="lowercase, digits, underscores"><Input value={form.code} disabled={form.existing} onChange={(e) => setForm({ ...form, code: e.target.value })} /></Field>
              <Field label="Name"><Input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></Field>
              <Field label="Audience"><Select value={form.audience} onChange={(e) => setForm({ ...form, audience: e.target.value })} options={["student", "agency", "employer", "enterprise"]} /></Field>
              <Field label="Billing interval"><Select value={form.interval} onChange={(e) => setForm({ ...form, interval: e.target.value })} options={[{ value: "month", label: "Monthly" }, { value: "year", label: "Yearly" }]} /></Field>
              <Field label={`Price (${form.currency})`}><Input type="number" min={0} step="0.01" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} /></Field>
              <Field label="AI credits per period"><Input type="number" min={0} value={form.ai_credits} onChange={(e) => setForm({ ...form, ai_credits: e.target.value })} /></Field>
              <Field label="Sort order"><Input type="number" value={form.sort_order} onChange={(e) => setForm({ ...form, sort_order: e.target.value })} /></Field>
            </div>
            <Field group label="Features (shown on the pricing card)"><TagInput value={form.features} onChange={(v) => setForm({ ...form, features: v })} max={12} aria-label="Features" /></Field>
            <Toggle label="Available for purchase" checked={form.is_active} onChange={(v) => setForm({ ...form, is_active: v })} />
            {form.existing && <p className="text-xs text-ink-3">Price changes apply at each subscriber&apos;s next renewal.</p>}
          </div>
        )}
      </Modal>
    </>
  );
}
