"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { EMPTY_REQ, formToBody, RequirementForm, type ReqForm } from "@/components/agency";
import { PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";

export default function NewRequirement() {
  const router = useRouter();
  const create = useAction((f: ReqForm) => api.post("/agency/requirements", formToBody(f)), {
    invalidate: ["/agency/requirements", "/agency/dashboard"], success: "Requirement created. Run matching to rank your students.",
    onSuccess: (r: any) => router.push(`/agency/requirements/${r.id}`),
  });
  return (
    <>
      <Link href="/agency/requirements" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Requirements</Link>
      <PageHeader title="New hiring requirement" />
      <RequirementForm initial={EMPTY_REQ} onSubmit={(f) => create.mutate(f)} submitting={create.isPending} submitLabel="Create requirement" />
    </>
  );
}
