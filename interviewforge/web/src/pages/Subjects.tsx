import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import { ErrorBox, Loading, fmtTime, useAsync } from "../components/ui";
import { IconKeyboard, StatusMark } from "../components/icons";

interface SubjectRow {
  key: string;
  label: string;
  group: string;
  questions: number;
  minutes: number;
  available: number;
  attempts: number;
  best: number | null;
  last: number | null;
  last_at: string | null;
  active_session: string | null;
}
interface SubjectsResponse {
  pass_mark: number;
  subjects: SubjectRow[];
  typing: { best: number | null; last: number | null; attempts: number };
}

/** Stand-alone, timed MCQ tests per subject — open to everyone, independent of the role path and unlocking. */
export default function Subjects() {
  useLang();
  const { goal } = useAuth();
  const nav = useNavigate();
  const d = useAsync(() => api<SubjectsResponse>("/subjects"), []);
  const [err, setErr] = useState<unknown>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [filter, setFilter] = useState("All");

  if (!goal) return <Navigate to="/onboarding" replace />;
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const data = d.data!;
  const groups = [...new Set(data.subjects.map((s) => s.group))];
  const shown = filter === "All" ? groups : [filter];

  const start = async (s: SubjectRow) => {
    if (s.active_session) return nav(`/session/${s.active_session}`);
    setBusy(s.key);
    setErr(null);
    try {
      const r = await api("/sessions", { body: { goalId: goal.id, kind: "subject", subjectKey: s.key } });
      nav(`/session/${r.session.id}`);
    } catch (e) {
      setErr(e);
      setBusy(null);
    }
  };

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{t("subjects")}</h1>
          <p className="muted">Timed tests on one subject at a time. They don't need unlocking and count toward your topic heatmap. Questions you haven't seen come first.</p>
        </div>
      </div>
      <ErrorBox error={err} />

      <div className="seg seg-links" role="tablist" aria-label="Subject groups" style={{ alignSelf: "flex-start" }}>
        {["All", "Skills", ...groups].map((g) => (
          <button key={g} role="tab" aria-selected={filter === g} className={filter === g ? "active" : ""} onClick={() => setFilter(g)}>
            {g}
          </button>
        ))}
      </div>

      {(filter === "All" || filter === "Skills") && (
        <section className="stack">
          <h2 style={{ margin: 0 }}>Skills</h2>
          <div className="subject-grid">
            <div className="card subject-card">
              <div className="row between">
                <strong className="row" style={{ gap: 8 }}>
                  <IconKeyboard /> Typing speed test
                </strong>
                {data.typing.best != null && <span className="chip">Best {Math.round(data.typing.best)} WPM</span>}
              </div>
              <span className="small muted">1–5 minutes · words per minute and accuracy, as used in some service-company and BPO assessments.</span>
              <div className="row between">
                <span className="tiny faint">{data.typing.attempts ? `${data.typing.attempts} attempts · last ${Math.round(data.typing.last ?? 0)} WPM` : "Not attempted yet"}</span>
                <Link className="btn sm primary" to="/subjects/typing">
                  {data.typing.attempts ? t("retake") : t("start")}
                </Link>
              </div>
            </div>
          </div>
        </section>
      )}

      {shown
        .filter((g) => g !== "Skills")
        .map((g) => (
          <section key={g} className="stack">
            <h2 style={{ margin: 0 }}>{g}</h2>
            <div className="subject-grid">
              {data.subjects
                .filter((s) => s.group === g)
                .map((s) => (
                  <div key={s.key} className="card subject-card">
                    <div className="row between">
                      <strong>{s.label}</strong>
                      {s.best != null &&
                        (s.best >= data.pass_mark ? <StatusMark kind="good">Best {Math.round(s.best)}%</StatusMark> : <StatusMark kind="warn">Best {Math.round(s.best)}%</StatusMark>)}
                    </div>
                    <span className="small muted">
                      {s.questions} questions · {s.minutes} min · {s.available} in bank
                    </span>
                    <div className="row between">
                      <span className="tiny faint">{s.attempts ? `${s.attempts} attempt${s.attempts > 1 ? "s" : ""}${s.last_at ? ` · ${fmtTime(s.last_at)}` : ""}` : "Not attempted yet"}</span>
                      <button className={`btn sm${s.attempts ? "" : " primary"}`} disabled={busy !== null || s.available === 0} onClick={() => start(s)}>
                        {busy === s.key ? "Starting…" : s.active_session ? t("continue") : s.attempts ? t("retake") : t("start")}
                      </button>
                    </div>
                  </div>
                ))}
            </div>
          </section>
        ))}
    </div>
  );
}
