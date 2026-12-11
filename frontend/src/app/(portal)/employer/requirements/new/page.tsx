"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { EMPTY_REQ, formToBody, RequirementForm, type ReqForm } from "@/components/agency";
import { PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";

export default function NewEmployerRequirement() {
  const router = useRouter();
  const create = useAction((f: ReqForm) => api.post("/employer/requirements", formToBody(f)), {
    invalidate: ["/employer/requirements", "/employer/dashboard"], success: "Requirement created. Share it with a partner agency next.",
    onSuccess: (r: any) => router.push(`/employer/requirements/${r.id}`),
  });
  return (
    <>
      <Link href="/employer/requirements" className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> Requirements</Link>
      <PageHeader title="New hiring requirement" />
      <RequirementForm mode="employer" initial={EMPTY_REQ} onSubmit={(f) => create.mutate(f)} submitting={create.isPending} submitLabel="Create requirement" />
    </>
  );
}
