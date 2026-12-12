"use client";

import { useParams } from "next/navigation";
import { EvidenceCard, type Evidence } from "@/components/trust";
import { Query } from "@/components/ui";
import { useApi } from "@/lib/hooks";

export default function VerifyBadge() {
  const { id } = useParams<{ id: string }>();
  const q = useApi<Evidence>(`/evidence/verify/${id}`, undefined, { retry: false });
  const key = useApi<any>("/evidence/public-key");

  return (
    <div className="mx-auto max-w-2xl px-5 py-10">
      <h1 className="font-display text-2xl font-extrabold tracking-tight text-ink">Skill badge verification</h1>
      <p className="mt-1 text-sm text-ink-2">TalentPilot signs each badge when it is issued. This page checks that signature now, so a changed score or name would show as invalid.</p>
      <div className="mt-6">
        <Query q={q}>{(e) => <EvidenceCard e={e} />}</Query>
      </div>
      {q.data?.signature && (
        <details className="mt-6 text-xs text-ink-3">
          <summary className="cursor-pointer hover:text-ink">Verify it yourself</summary>
          <p className="mt-2">Ed25519 signature over the payload as UTF-8 JSON with keys sorted and no whitespace. Key ID {q.data.key_id}.</p>
          <pre className="mt-2 overflow-x-auto rounded bg-surface-2 p-3">{JSON.stringify({ payload: q.data.payload, signature: q.data.signature }, null, 2)}</pre>
          {key.data && <pre className="mt-2 overflow-x-auto rounded bg-surface-2 p-3">{key.data.public_key_pem}</pre>}
        </details>
      )}
    </div>
  );
}
