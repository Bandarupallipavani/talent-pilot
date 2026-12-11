"use client";

import clsx from "clsx";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button, Field, Input } from "@/components/ui";
import { ApiError, homeFor } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const KINDS = [
  { id: "student", label: "Student / job seeker", hint: "Find and apply to jobs" },
  { id: "agency", label: "Placement agency", hint: "Place students with employers" },
  { id: "employer", label: "Employer / HR", hint: "Hire through agencies" },
] as const;

function pwProblems(p: string) {
  const out = [];
  // Mirrors the server rule (auth._strong).
  if (p.length < 10) out.push("at least 10 characters");
  if (!/[A-Za-z]/.test(p)) out.push("a letter");
  if (!/\d/.test(p)) out.push("a number");
  return out;
}

export default function RegisterPage() {
  const { register, user, loading } = useAuth();
  const router = useRouter();
  const [kind, setKind] = useState<(typeof KINDS)[number]["id"]>("student");
  const [f, setF] = useState({ full_name: "", email: "", password: "", organization_name: "", website: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const problems = pwProblems(f.password);

  useEffect(() => {
    if (!loading && user) router.replace(homeFor(user.role));
  }, [loading, user, router]);

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  return (
    <div className="mx-auto max-w-md px-5 py-14">
      <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mt-1 mb-6 text-sm text-ink-3">Free to start. Your data is never shared without your consent.</p>
      <fieldset className="mb-6">
        <legend className="mb-2 text-[13px] font-medium text-ink-2">I am a</legend>
        <div className="grid gap-2">
          {KINDS.map((k) => (
            <label key={k.id} className={clsx("flex cursor-pointer items-center justify-between rounded-md border px-3 py-2.5 text-sm", kind === k.id ? "border-accent bg-accent-soft" : "border-line-strong bg-surface hover:bg-surface-2")}>
              <span>
                <input type="radio" name="kind" className="sr-only" checked={kind === k.id} onChange={() => setKind(k.id)} />
                <span className="font-medium text-ink">{k.label}</span>
              </span>
              <span className="text-xs text-ink-3">{k.hint}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <form
        className="space-y-4"
        onSubmit={async (e) => {
          e.preventDefault();
          if (problems.length) return setError(`Password needs ${problems.join(", ")}.`);
          setBusy(true);
          setError(null);
          try {
            await register({ ...f, account_type: kind, organization_name: kind === "student" ? undefined : f.organization_name, website: f.website || undefined });
          } catch (err) {
            setError(err instanceof ApiError ? err.message : "Could not create the account");
          } finally {
            setBusy(false);
          }
        }}
      >
        <Field label="Full name"><Input required minLength={2} autoComplete="name" value={f.full_name} onChange={set("full_name")} /></Field>
        {kind !== "student" && (
          <>
            <Field label={kind === "agency" ? "Agency name" : "Company name"}><Input required value={f.organization_name} onChange={set("organization_name")} /></Field>
            <Field label="Website" hint="Optional"><Input type="url" placeholder="https://" value={f.website} onChange={set("website")} /></Field>
          </>
        )}
        <Field label="Work email"><Input type="email" required autoComplete="email" value={f.email} onChange={set("email")} /></Field>
        <Field label="Password" hint={f.password && problems.length ? `Needs ${problems.join(", ")}` : "At least 10 characters, including letters and numbers."}>
          <Input type="password" required autoComplete="new-password" value={f.password} onChange={set("password")} />
        </Field>
        {error && <p className="rounded-md bg-bad-soft px-3 py-2 text-sm text-bad" role="alert">{error}</p>}
        <Button type="submit" variant="primary" loading={busy} className="w-full">Create account</Button>
      </form>
      <p className="mt-6 text-sm text-ink-3">Already have an account? <Link href="/login" className="text-accent hover:underline">Sign in</Link></p>
    </div>
  );
}
