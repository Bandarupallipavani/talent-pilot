import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ErrorBox, Field } from "../components/ui";

function AuthFrame({ title, children, foot }: { title: string; children: React.ReactNode; foot?: React.ReactNode }) {
  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <Link to="/" className="brand" style={{ justifyContent: "center", paddingBottom: 18 }}>
          <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
        </Link>
        <div className="card">
          <h1 style={{ fontSize: "1.35rem" }}>{title}</h1>
          {children}
        </div>
        {foot && <p className="small muted" style={{ textAlign: "center", marginTop: 14 }}>{foot}</p>}
      </div>
    </div>
  );
}

declare global {
  interface Window {
    google?: any;
  }
}

function GoogleButton({ consent, onError }: { consent: boolean; onError: (e: unknown) => void }) {
  const { googleClientId, refresh } = useAuth();
  const nav = useNavigate();
  const ref = useRef<HTMLDivElement>(null);
  const consentRef = useRef(consent);
  consentRef.current = consent;
  useEffect(() => {
    if (!googleClientId || !ref.current) return;
    const render = () => {
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: async (r: { credential: string }) => {
          try {
            await api("/auth/google", { body: { credential: r.credential, consent: consentRef.current } });
            await refresh();
            nav("/app");
          } catch (e) {
            onError(e);
          }
        },
      });
      window.google.accounts.id.renderButton(ref.current, { theme: "outline", size: "large", width: 320, text: "continue_with" });
    };
    if (window.google?.accounts) return render();
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client";
    s.async = true;
    s.onload = render;
    document.head.appendChild(s);
  }, [googleClientId]);
  if (!googleClientId) return null;
  return (
    <>
      <div className="row" style={{ justifyContent: "center", margin: "14px 0 6px" }}>
        <div ref={ref} />
      </div>
      <div className="faint tiny" style={{ textAlign: "center" }}>
        or use email
      </div>
    </>
  );
}

export function Login() {
  const { refresh } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api("/auth/login", { body: { email, password } });
      await refresh();
      nav(params.get("next") || "/app");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <AuthFrame title="Welcome back" foot={<>New here? <Link to="/signup">Create a free account</Link></>}>
      <GoogleButton consent={true} onError={setError} />
      <form className="stack" onSubmit={submit} style={{ marginTop: 12 }}>
        <Field label="Email">
          <input type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Password">
          <input type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <ErrorBox error={error} />
        <button className="btn primary block" disabled={busy}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <Link to="/forgot" className="small">
          Forgot password?
        </Link>
      </form>
    </AuthFrame>
  );
}

export function Signup() {
  const { refresh } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!consent) return setError(new Error("Please accept the AI-usage and privacy terms to continue."));
    setBusy(true);
    setError(null);
    try {
      await api("/auth/signup", { body: { ...f, consent: true } });
      await refresh();
      nav("/onboarding");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };
  return (
    <AuthFrame title="Create your free account" foot={<>Already have an account? <Link to="/login">Sign in</Link></>}>
      <label className="row small" style={{ alignItems: "flex-start", gap: 8, margin: "4px 0 8px" }}>
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} style={{ marginTop: 3 }} />
        <span>
          I understand InterviewForge uses AI to generate questions and evaluate my answers, and I agree to the <Link to="/privacy">privacy &amp; AI-usage terms</Link>.
        </span>
      </label>
      <GoogleButton consent={consent} onError={setError} />
      <form className="stack" onSubmit={submit} style={{ marginTop: 12 }}>
        <Field label="Full name">
          <input type="text" autoComplete="name" required value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
        </Field>
        <Field label="Email">
          <input type="email" autoComplete="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />
        </Field>
        <Field label="Password" hint="At least 8 characters">
          <input type="password" autoComplete="new-password" required minLength={8} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
        </Field>
        <ErrorBox error={error} />
        <button className="btn primary block" disabled={busy}>
          {busy ? "Creating…" : "Create account"}
        </button>
      </form>
    </AuthFrame>
  );
}

export function Forgot() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [error, setError] = useState<unknown>(null);
  return (
    <AuthFrame title="Reset your password" foot={<Link to="/login">Back to sign in</Link>}>
      {sent ? (
        <p className="muted">If an account exists for {email}, we've sent a reset link. It's valid for one hour.</p>
      ) : (
        <form
          className="stack"
          onSubmit={async (e) => {
            e.preventDefault();
            try {
              await api("/auth/forgot", { body: { email } });
              setSent(true);
            } catch (err) {
              setError(err);
            }
          }}
        >
          <Field label="Email">
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </Field>
          <ErrorBox error={error} />
          <button className="btn primary block">Send reset link</button>
        </form>
      )}
    </AuthFrame>
  );
}

export function Reset() {
  const [params] = useSearchParams();
  const nav = useNavigate();
  const { refresh } = useAuth();
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  return (
    <AuthFrame title="Choose a new password">
      <form
        className="stack"
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api("/auth/reset", { body: { token: params.get("token"), password } });
            await refresh();
            nav("/app");
          } catch (err) {
            setError(err);
          }
        }}
      >
        <Field label="New password" hint="At least 8 characters">
          <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <ErrorBox error={error} />
        <button className="btn primary block">Save password</button>
      </form>
    </AuthFrame>
  );
}
