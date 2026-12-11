import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ErrorBox, Loading, Meter, fmtTime, toast, useAsync } from "../components/ui";
import { StatusMark } from "../components/icons";

export function JDAnalysisView({ analysis, gaps, company }: { analysis: any; gaps: any; company: string }) {
  const topics = Object.entries(analysis.topic_importance ?? {})
    .sort((a: any, b: any) => b[1] - a[1])
    .slice(0, 14) as [string, number][];
  return (
    <div className="stack lg">
      <div className="card stack">
        <div className="row between">
          <h3 style={{ margin: 0 }}>
            {analysis.role_title} · {company}
          </h3>
          <span className="chip">{analysis.source === "ai" ? "Extracted by AI" : "Extracted by keyword matching"}</span>
        </div>
        <div className="small muted">
          Experience: {analysis.experience_level} · Likely rounds: {analysis.likely_rounds?.join(", ") || "—"}
        </div>
        {analysis.injection_lines_removed > 0 && (
          <div className="callout warn small">We ignored {analysis.injection_lines_removed} line(s) in the document that looked like instructions aimed at an AI.</div>
        )}
        <div>
          <strong className="small">Required skills</strong>
          <div className="row" style={{ marginTop: 6 }}>
            {analysis.required_skills?.map((s: any) => (
              <span key={s.skill} className={`chip${s.importance >= 4 ? " accent" : ""}`} title={`Importance ${s.importance}/5`}>
                {s.skill} · {s.importance}
              </span>
            ))}
          </div>
        </div>
        {analysis.responsibilities?.length > 0 && (
          <details className="section">
            <summary>Responsibilities</summary>
            <div>
              <ul className="tight">
                {analysis.responsibilities.map((r: string) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            </div>
          </details>
        )}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Topics ranked by importance</h3>
          <table>
            <tbody>
              {topics.map(([t, w]) => (
                <tr key={t}>
                  <td>{t}</td>
                  <td style={{ width: "45%" }}>
                    <Meter value={(w / 5) * 100} label={`${t} importance`} />
                  </td>
                  <td className="num mono">{w}/5</td>
                </tr>
              ))}
            </tbody>
          </table>
          {analysis.extra_topics?.length > 0 && <p className="small faint" style={{ marginTop: 8 }}>JD-specific topics added to your technical interview: {analysis.extra_topics.join(", ")}.</p>}
        </div>
        <div className="card">
          <h3>Skill gap vs your resume</h3>
          {gaps?.has_resume ? (
            <div className="stack">
              <div className="row" style={{ gap: 8 }}>
                <span className="stat">
                  <span className="value">
                    {gaps.coverage}
                    <small>%</small>
                  </span>
                </span>
                <span className="small muted">of the JD's weighted skills appear on your resume</span>
              </div>
              {gaps.missing.length > 0 && (
                <div>
                  <strong className="small">Missing or not shown</strong>
                  <div className="row" style={{ marginTop: 6 }}>
                    {gaps.missing.map((s: any) => (
                      <span key={s.skill} className="chip">
                        {s.skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {gaps.matched.length > 0 && (
                <div>
                  <strong className="small">Matched</strong>
                  <div className="row" style={{ marginTop: 6 }}>
                    {gaps.matched.map((s: any) => (
                      <span key={s.skill} className="chip accent">
                        {s.skill}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <p className="muted small">Add your resume to this track to see which required skills you can already show.</p>
          )}
        </div>
      </div>

      {analysis.likely_questions?.length > 0 && (
        <div className="card">
          <h3>Likely questions to revise</h3>
          <ol className="tight">
            {analysis.likely_questions.map((q: string) => (
              <li key={q} style={{ marginBottom: 4 }}>
                {q}
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  );
}

export function JDList() {
  const { refreshGoals } = useAuth();
  const nav = useNavigate();
  const list = useAsync(() => api<{ jds: any[] }>("/jd"));
  const [err, setErr] = useState<unknown>(null);
  if (list.loading && !list.data) return <Loading />;
  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>Job descriptions</h1>
          <p className="muted">Each job description is its own track with its own plan, rounds and readiness score.</p>
        </div>
        <Link to="/onboarding" className="btn primary">
          Add a job description
        </Link>
      </div>
      <ErrorBox error={list.error || err} />
      {list.data?.jds.length ? (
        <div className="stack">
          {list.data.jds.map((j) => (
            <div className="card row between" key={j.id}>
              <div>
                <Link to={`/jd/${j.id}`} style={{ fontWeight: 600 }}>
                  {j.title || "Role"} · {j.company}
                </Link>
                <div className="tiny faint">Added {fmtTime(j.created_at)} · {j.placed_level ? "diagnostic done" : "diagnostic pending"}</div>
              </div>
              <div className="row">
                {j.goal_id && (
                  <button
                    className="btn sm"
                    onClick={async () => {
                      try {
                        await api(`/goals/${j.goal_id}`, { method: "PATCH", body: { activate: true } });
                        await refreshGoals();
                        nav("/app");
                      } catch (e) {
                        setErr(e);
                      }
                    }}
                  >
                    Switch to this track
                  </button>
                )}
                <Link className="btn sm ghost" to={`/jd/${j.id}`}>
                  Details
                </Link>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card empty-state">
          <p>No job descriptions yet. Upload one to get a custom plan and a mock of that company's interview.</p>
        </div>
      )}
    </div>
  );
}

export function JDDetail() {
  const { id } = useParams();
  const nav = useNavigate();
  const { refreshGoals, goals } = useAuth();
  const jd = useAsync(() => api<{ jd: any }>(`/jd/${id}`), [id]);
  const goal = goals.find((g) => g.jd_id === id);
  const dash = useAsync(() => (goal ? api(`/goals/${goal.id}/dashboard`) : Promise.resolve(null)), [goal?.id]);
  const [err, setErr] = useState<unknown>(null);
  if (jd.loading && !jd.data) return <Loading />;
  if (jd.error) return <ErrorBox error={jd.error} />;
  const j = jd.data!.jd;
  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{j.company}</h1>
          <p className="muted">{j.title}</p>
        </div>
        <div className="row">
          {goal && !goal.is_active && (
            <button
              className="btn primary"
              onClick={async () => {
                await api(`/goals/${goal.id}`, { method: "PATCH", body: { activate: true } });
                await refreshGoals();
                nav("/app");
              }}
            >
              Switch to this track
            </button>
          )}
          <button
            className="btn danger"
            onClick={async () => {
              if (!window.confirm(`Delete this job description and all progress for ${j.company}? This can't be undone.`)) return;
              try {
                await api(`/jd/${id}`, { method: "DELETE" });
                await refreshGoals();
                toast("Job description deleted.");
                nav("/jd");
              } catch (e) {
                setErr(e);
              }
            }}
          >
            Delete
          </button>
        </div>
      </div>
      <ErrorBox error={err} />
      {dash.data?.jd_readiness && (
        <div className="card row between">
          <div className="stat">
            <span className="label">JD readiness</span>
            <span className="value">
              {dash.data.jd_readiness.score}
              <small>%</small>
            </span>
          </div>
          <div className="small muted">
            Rounds {dash.data.jd_readiness.rounds_component}% · skills mastery {dash.data.jd_readiness.skills_component}%
          </div>
          {dash.data.jd_readiness.score >= 80 ? <StatusMark kind="good">Ready</StatusMark> : <StatusMark kind="warn">Keep going</StatusMark>}
        </div>
      )}
      <JDAnalysisView analysis={j.extracted} gaps={j.gap_analysis} company={j.company} />
    </div>
  );
}
