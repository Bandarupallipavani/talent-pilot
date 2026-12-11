import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, download } from "../lib/api";
import { useAuth } from "../lib/auth";
import { setLang, t, useLang } from "../lib/i18n";
import { ErrorBox, Field, toast } from "../components/ui";

const UI_LANGS = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी (Hindi)" },
  { code: "te", label: "తెలుగు (Telugu)" },
];

export default function Settings() {
  useLang();
  const { user, setUser, goals, goal, refreshGoals, logout } = useAuth();
  const nav = useNavigate();
  const [name, setName] = useState(user?.name ?? "");
  const [code, setCode] = useState("");
  const [batch, setBatch] = useState("");
  const [err, setErr] = useState<unknown>(null);
  const [delPw, setDelPw] = useState("");
  const [delConfirm, setDelConfirm] = useState("");

  const save = async (body: any, msg = "Saved.") => {
    setErr(null);
    try {
      const r = await api("/auth/me", { method: "PATCH", body });
      setUser(r.user);
      toast(msg);
    } catch (e) {
      setErr(e);
    }
  };

  return (
    <div className="stack lg" style={{ maxWidth: 760 }}>
      <h1>{t("settings")}</h1>
      <ErrorBox error={err} />

      <div className="card stack">
        <h3>Profile</h3>
        <Field label="Name">
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} />
            <button className="btn" onClick={() => save({ name })}>
              Save
            </button>
          </div>
        </Field>
        <Field label="App language" hint="Explanations can also be translated per answer into more languages.">
          <select
            value={user?.language ?? "en"}
            onChange={(e) => {
              setLang(e.target.value);
              save({ language: e.target.value }, "Language updated.");
            }}
          >
            {UI_LANGS.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label}
              </option>
            ))}
          </select>
        </Field>
      </div>

      <div className="card stack">
        <h3>College</h3>
        {user?.college_id ? (
          <p className="muted small" style={{ margin: 0 }}>
            You're linked to a college. Its placement staff can see your progress summary (readiness, rounds passed, study time) — not your answers.
          </p>
        ) : (
          <p className="muted small" style={{ margin: 0 }}>
            Got a code from your placement cell? Join to share your progress summary with them.
          </p>
        )}
        <div className="grid cols-2">
          <Field label="College code">
            <input type="text" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="e.g. 7KD2PQ9A" />
          </Field>
          <Field label="Batch / section (optional)">
            <input type="text" value={batch} onChange={(e) => setBatch(e.target.value)} placeholder="e.g. CSE-2027-A" />
          </Field>
        </div>
        <div>
          <button className="btn" disabled={!code && !batch} onClick={() => save({ ...(code ? { join_code: code } : {}), ...(batch ? { batch } : {}) }, "College details saved.")}>
            Save college details
          </button>
        </div>
      </div>

      <div className="card stack">
        <h3>Preparation tracks</h3>
        {goals.map((g) => (
          <div key={g.id} className="row between">
            <div>
              <strong>{g.mode === "jd" ? `${g.jd_company ?? g.company_name} (JD)` : g.role_label}</strong>
              <div className="tiny faint">
                {g.company_label} · {g.daily_hours} h/day{g.placed_label ? ` · ${g.placed_label}` : " · diagnostic pending"}
                {g.has_resume ? " · resume attached" : ""}
              </div>
            </div>
            <div className="row">
              {g.has_resume && (
                <button
                  className="btn sm ghost"
                  onClick={async () => {
                    await api(`/goals/${g.id}/resume`, { method: "DELETE" });
                    await refreshGoals();
                    toast("Resume deleted.");
                  }}
                >
                  Delete resume
                </button>
              )}
              {g.id === goal?.id ? (
                <span className="chip accent">Active</span>
              ) : (
                <button
                  className="btn sm"
                  onClick={async () => {
                    await api(`/goals/${g.id}`, { method: "PATCH", body: { activate: true } });
                    await refreshGoals();
                    nav("/app");
                  }}
                >
                  Make active
                </button>
              )}
            </div>
          </div>
        ))}
        <div>
          <Link to="/onboarding" className="btn sm">
            Add another track
          </Link>
        </div>
      </div>

      <div className="card stack">
        <h3>Privacy</h3>
        <p className="small muted" style={{ margin: 0 }}>
          Read how we use AI and your data in the <Link to="/privacy">privacy &amp; AI-usage disclosure</Link>.
        </p>
        <div>
          <button className="btn" onClick={() => download("/me/export", "interviewforge-my-data.json").catch(setErr)}>
            Download all my data (JSON)
          </button>
        </div>
        <hr className="divider" />
        <strong style={{ color: "var(--bad)" }}>Delete my account and all data</strong>
        <p className="small muted" style={{ margin: 0 }}>
          This permanently deletes your profile, resumes, job descriptions, answers, plans and progress. It cannot be undone.
        </p>
        <div className="grid cols-2">
          <Field label='Type "DELETE" to confirm'>
            <input type="text" value={delConfirm} onChange={(e) => setDelConfirm(e.target.value)} />
          </Field>
          <Field label="Password" hint="Leave empty if you signed up with Google">
            <input type="password" value={delPw} onChange={(e) => setDelPw(e.target.value)} />
          </Field>
        </div>
        <div>
          <button
            className="btn danger"
            disabled={delConfirm !== "DELETE"}
            onClick={async () => {
              try {
                await api("/me", { method: "DELETE", body: { confirm: "DELETE", password: delPw || undefined } });
                await logout();
                nav("/");
              } catch (e) {
                setErr(e);
              }
            }}
          >
            Delete everything
          </button>
        </div>
      </div>

      <div className="card stack">
        <h3>Feedback</h3>
        <FeedbackForm />
      </div>
    </div>
  );
}

function FeedbackForm() {
  const [msg, setMsg] = useState("");
  const [kind, setKind] = useState("general");
  const [err, setErr] = useState<unknown>(null);
  return (
    <div className="stack">
      <select value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Feedback type">
        <option value="general">General</option>
        <option value="bug">Something is broken</option>
        <option value="evaluation">My answer was graded unfairly</option>
        <option value="feature">Feature request</option>
      </select>
      <textarea value={msg} onChange={(e) => setMsg(e.target.value)} placeholder="Tell us what you think" style={{ minHeight: 90 }} />
      <ErrorBox error={err} />
      <div>
        <button
          className="btn"
          disabled={msg.trim().length < 3}
          onClick={async () => {
            try {
              await api("/feedback", { body: { kind, message: msg, context: { path: location.pathname } } });
              setMsg("");
              toast("Thanks for the feedback!");
            } catch (e) {
              setErr(e);
            }
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}
