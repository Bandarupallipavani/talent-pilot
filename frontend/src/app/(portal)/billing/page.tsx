"use client";

import { Check } from "lucide-react";
import { Badge, Button, Notice, PageHeader, Panel, Query, StatusBadge, Table, Td, Th } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { fmtDate, humanize, money } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";

const AUDIENCE: Record<string, string> = { student: "student", agency_admin: "agency", recruiter: "agency", employer: "employer" };
const OWNER_ROLES = ["student", "agency_admin", "employer"];

declare global {
  interface Window { Razorpay?: any }
}

function loadRazorpay(): Promise<void> {
  if (window.Razorpay) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("Couldn't load the payment window. Check your connection or ad blocker."));
    document.body.appendChild(s);
  });
}

export default function BillingPage() {
  const { user } = useAuth();
  const plans = useApi<any[]>("/billing/plans");
  const sub = useApi<any>("/billing/subscription");
  const inv = ["/billing/subscription"];
  const canChange = !!user && OWNER_ROLES.includes(user.role);

  const verify = useAction((r: any) => api.post("/billing/verify", r), { invalidate: inv, success: "Payment verified — plan activated." });
  const checkout = useAction(async (code: string) => {
    const r: any = await api.post("/billing/checkout", { plan_code: code });
    if (r.activated) return r;
    await loadRazorpay();
    await new Promise<void>((resolve) => {
      const rz = new window.Razorpay({
        key: r.key_id, order_id: r.order_id, amount: r.amount, currency: r.currency, name: r.name, description: r.description,
        prefill: { name: user?.full_name, email: user?.email },
        handler: (resp: any) => { verify.mutate(resp); resolve(); },
        modal: { ondismiss: () => resolve() },
      });
      rz.open();
    });
    return r;
  }, { invalidate: inv, success: (r: any) => (r.activated ? "Plan activated." : null) });
  const cancel = useAction(() => api.post("/billing/cancel"), { invalidate: inv, success: "Your plan will end at the close of this billing period." });

  return (
    <>
      <PageHeader title="Billing" description="Plans, AI credits and payment history for your account." />
      <Query q={sub}>
        {(s) => (
          <div className="space-y-6">
            {!s.gateway_configured && (
              <Notice tone="info" title="Online payments aren't configured on this server">
                Free plans can be activated now. Paid upgrades need Razorpay keys (RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET) — see docs/INTEGRATIONS.md.
              </Notice>
            )}
            <Panel title="Current plan" actions={s.subscription && canChange && !s.subscription.cancel_at_period_end && s.plan?.price_minor > 0 && <Button size="sm" variant="ghost" loading={cancel.isPending} onClick={() => cancel.mutate()}>Cancel at period end</Button>}>
              {s.plan ? (
                <div className="grid gap-4 sm:grid-cols-4">
                  <div><div className="text-xs text-ink-3">Plan</div><div className="text-lg font-semibold text-ink">{s.plan.name}</div><StatusBadge status={s.subscription.status} /></div>
                  <div><div className="text-xs text-ink-3">AI credits left</div><div className="num text-lg font-semibold text-ink">{s.subscription.credits_remaining}<span className="text-sm font-normal text-ink-3"> / {s.plan.ai_credits}</span></div></div>
                  <div><div className="text-xs text-ink-3">Credits used this period</div><div className="num text-lg font-semibold text-ink">{s.credits_used}</div></div>
                  <div><div className="text-xs text-ink-3">{s.subscription.cancel_at_period_end ? "Ends" : "Renews"}</div><div className="num text-lg font-semibold text-ink">{fmtDate(s.subscription.current_period_end)}</div></div>
                </div>
              ) : <p className="text-sm text-ink-3">No plan yet — choose one below.</p>}
              {Object.keys(s.usage ?? {}).length > 0 && (
                <div className="mt-4 border-t border-line pt-3 text-xs text-ink-3">
                  Usage this period: {Object.entries(s.usage).map(([k, v]) => `${humanize(k)} ${v}`).join(" · ")}
                </div>
              )}
            </Panel>

            <Query q={plans}>
              {(ps) => {
                const mine = ps.filter((p) => !user || user.role === "super_admin" || p.audience === AUDIENCE[user.role]);
                return (
                  <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                    {mine.map((p) => {
                      const current = s.plan?.code === p.code;
                      const paidBlocked = p.price_minor > 0 && !s.gateway_configured;
                      return (
                        <section key={p.id} className={`flex flex-col rounded-lg border bg-surface p-4 shadow-panel ${current ? "border-accent" : "border-line"}`}>
                          <div className="flex items-baseline justify-between gap-2">
                            <h3 className="font-semibold text-ink">{p.name}</h3>
                            {user?.role === "super_admin" && <Badge>{p.audience}</Badge>}
                            {current && <Badge tone="accent">Current</Badge>}
                          </div>
                          <div className="mt-2"><span className="num text-2xl font-semibold text-ink">{p.price_minor ? money(p.price_minor, p.currency) : "Free"}</span>{p.price_minor > 0 && <span className="text-sm text-ink-3"> / {p.interval === "year" ? "year" : "month"}</span>}</div>
                          <div className="num mt-1 text-xs text-ink-3">{p.ai_credits} AI credits per period</div>
                          <ul className="mt-3 flex-1 space-y-1 text-sm text-ink-2">{p.features.map((f: string) => <li key={f} className="flex gap-2"><Check className="mt-0.5 size-3.5 shrink-0 text-ok" />{f}</li>)}</ul>
                          {canChange && !current && (
                            <Button className="mt-4" variant={p.price_minor ? "primary" : "secondary"} disabled={paidBlocked} title={paidBlocked ? "Payments not configured" : undefined}
                              loading={checkout.isPending && checkout.variables === p.code} onClick={() => checkout.mutate(p.code)}>
                              {p.price_minor ? `Upgrade to ${p.name}` : `Switch to ${p.name}`}
                            </Button>
                          )}
                        </section>
                      );
                    })}
                  </div>
                );
              }}
            </Query>

            <Panel title="Payments" flush>
              {s.payments.length ? (
                <Table>
                  <thead><tr><Th>Date</Th><Th>Order</Th><Th className="text-right">Amount</Th><Th>Status</Th></tr></thead>
                  <tbody>{s.payments.map((p: any) => <tr key={p.id}><Td className="whitespace-nowrap">{fmtDate(p.created_at, true)}</Td><Td className="num text-xs">{p.provider_order_id}</Td><Td className="num text-right">{money(p.amount_minor, p.currency)}</Td><Td><StatusBadge status={p.status} /></Td></tr>)}</tbody>
                </Table>
              ) : <p className="px-4 py-4 text-sm text-ink-3">No payments yet.</p>}
            </Panel>
          </div>
        )}
      </Query>
    </>
  );
}
