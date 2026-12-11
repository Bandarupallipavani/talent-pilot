"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { formToBody, reqToForm, RequirementForm, type ReqForm } from "@/components/agency";
import { Notice, PageHeader, Query } from "@/components/ui";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";

export default function EditRequirement() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const path = `/agency/requirements/${id}`;
  const q = useApi<any>(path);
  const save = useAction((f: ReqForm) => api.patch(path, formToBody(f)), {
    invalidate: [path, "/agency/requirements"], success: "Saved. Re-run matching to apply the new criteria.", onSuccess: () => router.push(path),
  });
  return (
    <Query q={q}>
      {(r) => (
        <>
          <Link href={path} className="mb-3 inline-flex items-center gap-1 text-sm text-ink-3 hover:text-ink"><ArrowLeft className="size-4" /> {r.title}</Link>
          <PageHeader title="Edit requirement" />
          {r.from_employer ? <Notice tone="info" title="This requirement belongs to an employer partner">Only the employer can change it.</Notice> : (
            <RequirementForm initial={reqToForm(r)} onSubmit={(f) => save.mutate(f)} submitting={save.isPending} submitLabel="Save changes" />
          )}
        </>
      )}
    </Query>
  );
}
