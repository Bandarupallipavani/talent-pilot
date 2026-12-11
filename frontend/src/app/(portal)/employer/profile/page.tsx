"use client";

import { useEffect, useState } from "react";
import { Badge, Button, Field, Input, PageHeader, Panel, Query, Select, Textarea } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useAction, useApi } from "@/lib/hooks";

export default function EmployerProfile() {
  const { reload } = useAuth();
  const q = useApi<any>("/employer/profile");
  const [f, setF] = useState({ company_name: "", website: "", industry: "", size: "", description: "", location: "", company_type: "unknown" });
  useEffect(() => {
    const d = q.data;
    if (d) setF({ company_name: d.company?.name ?? "", website: d.company?.careers_url ?? "", industry: d.employer.industry ?? d.company?.industry ?? "", size: d.employer.size ?? "",
      description: d.employer.description ?? "", location: d.company?.location ?? "", company_type: d.company?.company_type ?? "unknown" });
  }, [q.data]);
  const save = useAction(() => api.patch("/employer/profile", f), { invalidate: ["/employer/profile"], success: "Company profile saved.", onSuccess: () => reload() });
  const ev = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  return (
    <>
      <PageHeader title="Company profile" description="Shown to partner agencies and on your job posts." />
      <Query q={q}>
        {(d) => (
          <Panel title={<span className="flex items-center gap-2">{d.company?.name}{d.employer.verified ? <Badge tone="ok">Verified</Badge> : <Badge>Unverified</Badge>}</span>} actions={<Button variant="primary" size="sm" loading={save.isPending} onClick={() => save.mutate()}>Save</Button>}>
            <div className="grid max-w-3xl gap-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Company name"><Input value={f.company_name} onChange={ev("company_name")} /></Field>
                <Field label="Careers / website URL"><Input type="url" value={f.website} onChange={ev("website")} /></Field>
                <Field label="Industry"><Input value={f.industry} onChange={ev("industry")} /></Field>
                <Field label="Location"><Input value={f.location} onChange={ev("location")} /></Field>
                <Field label="Company size"><Select value={f.size} onChange={ev("size")} options={[{ value: "", label: "—" }, ...["1-10", "11-50", "51-200", "201-1000", "1001-5000", "5000+"].map((v) => ({ value: v, label: v }))]} /></Field>
                <Field label="Type"><Select value={f.company_type} onChange={ev("company_type")} options={[{ value: "unknown", label: "—" }, { value: "startup", label: "Startup" }, { value: "sme", label: "SME" }, { value: "mnc", label: "MNC" }]} /></Field>
              </div>
              <Field label="About"><Textarea className="min-h-32" maxLength={5000} value={f.description} onChange={ev("description")} /></Field>
              {!d.employer.verified && <p className="text-xs text-ink-3">Verification is done by TalentPilot administrators.</p>}
            </div>
          </Panel>
        )}
      </Query>
    </>
  );
}
