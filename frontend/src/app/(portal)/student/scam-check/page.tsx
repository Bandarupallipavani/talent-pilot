"use client";

import { ShieldCheck } from "lucide-react";
import { useState } from "react";
import { ScamBadge, ScamSignals, type ScamCheck } from "@/components/trust";
import { Button, Field, Input, Notice, PageHeader, Panel, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";

const SAFE_HABITS = [
  "Genuine employers never charge a registration, training, laptop or security-deposit fee.",
  "Check the recruiter's email domain against the company's official careers page (tcs.com, not tcs-careers.in or a Gmail address).",
  "Don't share an OTP, CVV, UPI PIN or bank login with anyone, for any reason.",
  "Be wary of offers with no interview, \"daily payout\" tasks, or pressure to pay within hours.",
  "Share Aadhaar, PAN or bank details only after a verified offer, through the company's official HR system.",
];

export default function ScamCheckPage() {
  const [f, setF] = useState({ text: "", sender: "", company: "" });
  const [res, setRes] = useState<(ScamCheck & { disclaimer: string }) | null>(null);
  const check = useAction(() => api.post("/scam/check", { text: f.text, sender: f.sender || undefined, company: f.company || undefined }), {
    onSuccess: (r: any) => setRes(r),
  });

  return (
    <>
      <PageHeader
        title="Scam check"
        description="Paste a job post, recruiter email, WhatsApp message or offer letter. TalentPilot checks it for the patterns used in fake job offers and explains what it found. Nothing you paste is stored."
      />
      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <div className="space-y-6">
          <Panel title="What did you receive?">
            <div className="space-y-4">
              <Field label="Message or job post"><Textarea rows={10} value={f.text} onChange={(e) => setF({ ...f, text: e.target.value })} placeholder="Paste the full text here…" /></Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Sender's email (optional)" hint="Lets us check the domain"><Input value={f.sender} onChange={(e) => setF({ ...f, sender: e.target.value })} placeholder="hr@company.com" /></Field>
                <Field label="Company it claims to be from (optional)"><Input value={f.company} onChange={(e) => setF({ ...f, company: e.target.value })} placeholder="e.g. Infosys" /></Field>
              </div>
              <Button variant="primary" icon={<ShieldCheck className="size-4" />} disabled={f.text.trim().length < 20} loading={check.isPending} onClick={() => check.mutate()}>Check for scam signs</Button>
            </div>
          </Panel>
          {res && (
            <Panel title="Result" actions={<ScamBadge check={res} always />}>
              {res.level === "low" ? (
                <Notice tone="ok" title="No common scam patterns found">
                  That doesn&apos;t prove it&apos;s genuine. If anything asks you for money, stop and verify the recruiter through the company&apos;s official website.
                </Notice>
              ) : (
                <div className="space-y-3">
                  <Notice tone={res.level === "high" ? "bad" : "warn"} title={res.level === "high" ? "Strong signs of a job scam. Don't pay or share documents." : "Some warning signs. Verify before you respond."} />
                  <ScamSignals check={res} />
                </div>
              )}
              {res.notes.length > 0 && <ul className="mt-3 list-disc pl-4 text-sm text-ink-2">{res.notes.map((n) => <li key={n}>{n}</li>)}</ul>}
              <p className="mt-4 text-xs text-ink-3">{res.disclaimer}</p>
            </Panel>
          )}
        </div>
        <Panel title="Stay safe">
          <ul className="list-disc space-y-2 pl-4 text-sm text-ink-2">{SAFE_HABITS.map((h) => <li key={h}>{h}</li>)}</ul>
          <p className="mt-4 text-xs text-ink-3">Lost money to a job scam? Report it at once on the National Cyber Crime portal (cybercrime.gov.in) or call 1930.</p>
        </Panel>
      </div>
    </>
  );
}
