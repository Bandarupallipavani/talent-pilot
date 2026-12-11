import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { Catalog, Goal } from "../lib/types";
import { ErrorBox, Field, Loading, useAsync } from "../components/ui";
import { JDAnalysisView } from "./JD";

const EXPERIENCE = [
  { v: "fresher", l: "Fresher", d: "Student or < 1 year" },
  { v: "1-3", l: "1–3 years", d: "Early career" },
  { v: "3-5", l: "3–5 years", d: "Adds system design" },
  { v: "5+", l: "5+ years", d: "Senior" },
];
const HOURS = [
  { v: 1, l: "1 hour" },
  { v: 2, l: "2 hours" },
  { v: 3, l: "3 hours" },
  { v: 4, l: "4+ hours" },
];

function Choice<T extends string | number>({ value, current, onPick, title, sub }: { value: T; current: T; onPick: (v: T) => void; title: string; sub?: string }) {
  return (
    <button type="button" className="choice" aria-pressed={current === value} onClick={() => onPick(value)}>
      <strong>{title}</strong>
      {sub && <small>{sub}</small>}
    </button>
  );
}

export function ResumeInput({ file, setFile, text, setText }: { file: File | null; setFile: (f: File | null) => void; text: string; setText: (s: string) => void }) {
  const [drag, setDrag] = useState(false);
  const [paste, setPaste] = useState(false);
  return (
    <div className="stack">
      <div
        className={`dropzone${drag ? " drag" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]);
        }}
      >
        {file ? (
          <div className="row" style={{ justifyContent: "center" }}>
            <span>{file.name}</span>
            <button type="button" className="btn sm ghost" onClick={() => setFile(null)}>
              Remove
            </button>
          </div>
        ) : (
          <label style={{ cursor: "pointer" }}>
            <input type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
            Drop a PDF, DOCX or TXT here, or <span style={{ color: "var(--accent)" }}>browse</span> (max 5 MB)
          </label>
        )}
      </div>
      {!file && (
        <button type="button" className="btn sm ghost" onClick={() => setPaste(!paste)} style={{ alignSelf: "flex-start" }}>
          {paste ? "Hide text box" : "…or paste the text instead"}
        </button>
      )}
      {paste && !file && <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Paste text here" />}
    </div>
  );
}

export default function Onboarding() {
  const nav = useNavigate();
  const { refreshGoals, goals } = useAuth();
  const cat = useAsync(() => api<Catalog>("/catalog"));
  const [mode, setMode] = useState<"role" | "jd" | null>(null);
  const [f, setF] = useState({ role_key: "fullstack", experience: "fresher", daily_hours: 2, company_type: "product", company_name: "", exam_date: "" });
  const [resume, setResume] = useState<File | null>(null);
  const [resumeText, setResumeText] = useState("");
  const [jdFile, setJdFile] = useState<File | null>(null);
  const [jdText, setJdText] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<{ goal: Goal; jd?: any } | null>(null);

  if (cat.loading) return <Loading />;
  const today = new Date().toISOString().slice(0, 10);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const fd = new FormData();
      for (const [k, v] of Object.entries(f)) if (v !== "") fd.append(k, String(v));
      if (resume) fd.append("resume", resume);
      else if (resumeText.trim()) fd.append("resume_text", resumeText);
      let out: { goal: Goal; jd?: any };
      if (mode === "jd") {
        fd.set("company", f.company_name);
        if (jdFile) fd.append("jd", jdFile);
        else fd.append("jd_text", jdText);
        out = await api("/jd", { form: fd });
      } else out = await api("/goals", { form: fd });
      await refreshGoals();
      setCreated(out);
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  const startDiagnostic = async () => {
    setBusy(true);
    try {
      const r = await api("/sessions", { body: { goalId: created!.goal.id, kind: "diagnostic" } });
      nav(`/session/${r.session.id}`);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  };

  return (
    <div className="landing" style={{ maxWidth: 820, paddingTop: 28 }}>
      <div className="row between" style={{ marginBottom: 18 }}>
        <span className="brand" style={{ padding: 0 }}>
          <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
        </span>
        {goals.length > 0 && <Link to="/app">Back to dashboard</Link>}
      </div>

      {created ? (
        <div className="stack lg">
          <div className="card">
            <h1>You're set up.</h1>
            <p className="muted">
              Next: a 15-minute diagnostic — about 13 questions across aptitude, core technical topics, one or two interview questions and one HR question. Difficulty adapts as you go.
              We use it to place you at the right level and build your day-by-day plan.
            </p>
            <ul className="tight muted small">
              <li>It's timed; you can't pause it, but if your connection drops you can resume where you left off.</li>
              <li>Copy-paste is disabled during assessed tests.</li>
              <li>Answer honestly — guessing just places you at the wrong level.</li>
            </ul>
            <div className="row" style={{ marginTop: 14 }}>
              <button className="btn primary" onClick={startDiagnostic} disabled={busy}>
                {busy ? "Starting…" : "Start the diagnostic"}
              </button>
              <Link to="/app" className="btn ghost">
                Later
              </Link>
            </div>
            <ErrorBox error={error} />
          </div>
          {created.jd && <JDAnalysisView analysis={created.jd.analysis} gaps={created.jd.gaps} company={created.jd.company} />}
          {created.goal.resume_profile?.skills?.length ? (
            <div className="card">
              <h3>From your resume</h3>
              <div className="row">
                {created.goal.resume_profile.skills.slice(0, 20).map((s) => (
                  <span className="chip" key={s}>
                    {s}
                  </span>
                ))}
              </div>
              <p className="small faint" style={{ marginTop: 10, marginBottom: 0 }}>
                Interviewers will ask about your projects and the choices you made. Contact details were removed before analysis.
              </p>
            </div>
          ) : null}
        </div>
      ) : !mode ? (
        <div className="stack lg">
          <div>
            <h1>How do you want to prepare?</h1>
            <p className="muted">You can add more tracks later — each has its own plan and progress.</p>
          </div>
          <div className="grid cols-2">
            <button className="choice" style={{ padding: 20 }} onClick={() => setMode("role")}>
              <strong style={{ fontSize: "1.05rem" }}>Role-based path</strong>
              <small>A structured journey from basics to company-ready for a target role — Basic → Intermediate → Advanced → Company-level.</small>
            </button>
            <button className="choice" style={{ padding: 20 }} onClick={() => setMode("jd")}>
              <strong style={{ fontSize: "1.05rem" }}>Prep for a specific job</strong>
              <small>Upload a job description. We extract the skills, rank topics by importance, find gaps against your resume and simulate that company's interview.</small>
            </button>
          </div>
        </div>
      ) : (
        <form className="stack lg" onSubmit={submit}>
          <div>
            <button type="button" className="btn ghost sm" onClick={() => setMode(null)}>
              ← Change mode
            </button>
            <h1 style={{ marginTop: 8 }}>{mode === "role" ? "Your target" : "The job you're preparing for"}</h1>
          </div>

          {mode === "role" ? (
            <div className="card stack">
              <Field label="Target role">
                <div className="choice-grid">
                  {cat.data!.roles.map((r) => (
                    <Choice key={r.key} value={r.key} current={f.role_key} onPick={(v) => setF({ ...f, role_key: v })} title={r.label} />
                  ))}
                </div>
              </Field>
            </div>
          ) : (
            <div className="card stack">
              <Field label="Company name">
                <input type="text" required value={f.company_name} onChange={(e) => setF({ ...f, company_name: e.target.value })} placeholder="e.g. Acme Payments" />
              </Field>
              <Field label="Job description" hint="Upload the JD file or paste its text. Any instructions hidden in the document are ignored.">
                <ResumeInput file={jdFile} setFile={setJdFile} text={jdText} setText={setJdText} />
              </Field>
            </div>
          )}

          <div className="card stack">
            {mode === "role" && (
              <Field label="Experience">
                <div className="choice-grid">
                  {EXPERIENCE.map((x) => (
                    <Choice key={x.v} value={x.v} current={f.experience} onPick={(v) => setF({ ...f, experience: v })} title={x.l} sub={x.d} />
                  ))}
                </div>
              </Field>
            )}
            <Field label="How much time can you study each day?">
              <div className="choice-grid">
                {HOURS.map((x) => (
                  <Choice key={x.v} value={x.v} current={f.daily_hours} onPick={(v) => setF({ ...f, daily_hours: v })} title={x.l} />
                ))}
              </div>
            </Field>
            <Field label="Target company type">
              <div className="choice-grid">
                {cat.data!.companies.map((c) => (
                  <Choice key={c.key} value={c.key} current={f.company_type} onPick={(v) => setF({ ...f, company_type: v })} title={c.label} sub={`Pass mark ${c.pass_mark}%`} />
                ))}
              </div>
            </Field>
            <div className="grid cols-2">
              {mode === "role" && (
                <Field label="Dream company (optional)">
                  <input type="text" value={f.company_name} onChange={(e) => setF({ ...f, company_name: e.target.value })} placeholder="e.g. Infosys, Razorpay" />
                </Field>
              )}
              <Field label="Exam / interview date (optional)" hint="We'll fit the plan before this date.">
                <input type="date" min={today} value={f.exam_date} onChange={(e) => setF({ ...f, exam_date: e.target.value })} />
              </Field>
            </div>
          </div>

          <div className="card stack">
            <Field label="Resume (optional)" hint="Used for personalised questions and the skill-gap analysis. Contact details are removed and the text is encrypted.">
              <ResumeInput file={resume} setFile={setResume} text={resumeText} setText={setResumeText} />
            </Field>
          </div>

          <ErrorBox error={error} />
          <div className="row">
            <button className="btn primary" disabled={busy}>
              {busy ? (mode === "jd" ? "Analysing the job description…" : "Saving…") : "Continue"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
