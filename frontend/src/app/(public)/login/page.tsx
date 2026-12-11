"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { Button, Field, Input } from "@/components/ui";
import { ApiError, homeFor } from "@/lib/api";
import { useAuth } from "@/lib/auth";

function LoginForm() {
  const { login, user, loading } = useAuth();
  const router = useRouter();
  const next = useSearchParams().get("next");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!loading && user) router.replace(next && next.startsWith("/") && !next.startsWith("//") ? next : homeFor(user.role));
  }, [loading, user, next, router]);

  return (
    <form
      className="space-y-4"
      onSubmit={async (e) => {
        e.preventDefault();
        setError(null);
        setBusy(true);
        try {
          await login(email.trim(), password);
        } catch (err) {
          setError(err instanceof ApiError ? err.message : "Could not sign in");
        } finally {
          setBusy(false);
        }
      }}
    >
      <Field label="Email">
        <Input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
      </Field>
      <Field label="Password">
        <Input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
      </Field>
      {error && <p className="rounded-md bg-bad-soft px-3 py-2 text-sm text-bad" role="alert">{error}</p>}
      <Button type="submit" variant="primary" loading={busy} className="w-full">Sign in</Button>
    </form>
  );
}

export default function LoginPage() {
  return (
    <div className="mx-auto max-w-sm px-5 py-16">
      <h1 className="text-2xl font-semibold tracking-tight">Sign in</h1>
      <p className="mt-1 mb-8 text-sm text-ink-3">Students, agencies, employers and administrators all sign in here.</p>
      <Suspense>
        <LoginForm />
      </Suspense>
      <p className="mt-6 text-sm text-ink-3">
        New to TalentPilot? <Link href="/register" className="text-accent hover:underline">Create an account</Link>
      </p>
    </div>
  );
}
