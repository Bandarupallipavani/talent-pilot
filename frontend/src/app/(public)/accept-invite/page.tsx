"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, Field, Input } from "@/components/ui";
import { ApiError, homeFor } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function AcceptForm() {
  const token = useSearchParams().get("token") || "";
  const { acceptInvite } = useAuth();
  const router = useRouter();
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  if (!token) return <p className="rounded-md bg-bad-soft px-3 py-2 text-sm text-bad">This invitation link is incomplete. Ask your agency to resend it.</p>;
  return (
    <form
      className="space-y-4"
      onSubmit={async (e) => {
        e.preventDefault();
        if (pw !== pw2) return setError("The passwords don't match.");
        setBusy(true);
        setError(null);
        try {
          const u = await acceptInvite(token, pw);
          router.replace(u.role === "student" ? "/settings?tab=privacy" : homeFor(u.role));
        } catch (err) {
          setError(err instanceof ApiError ? err.message : "Could not accept the invitation");
        } finally {
          setBusy(false);
        }
      }}
    >
      <Field label="Choose a password" hint="At least 10 characters, including letters and numbers.">
        <Input type="password" required autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} />
      </Field>
      <Field label="Repeat password"><Input type="password" required autoComplete="new-password" value={pw2} onChange={(e) => setPw2(e.target.value)} /></Field>
      {error && <p className="rounded-md bg-bad-soft px-3 py-2 text-sm text-bad" role="alert">{error}</p>}
      <Button type="submit" variant="primary" loading={busy} className="w-full">Activate account</Button>
    </form>
  );
}

export default function AcceptInvitePage() {
  return (
    <div className="mx-auto max-w-sm px-5 py-16">
      <h1 className="text-2xl font-semibold tracking-tight">Activate your account</h1>
      <p className="mt-1 mb-8 text-sm text-ink-3">
        An agency created this account for you. After setting a password you&apos;ll be asked whether to let them manage your
        placement — you can say no.
      </p>
      <Suspense>
        <AcceptForm />
      </Suspense>
    </div>
  );
}
