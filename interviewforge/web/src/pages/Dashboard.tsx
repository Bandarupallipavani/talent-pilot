import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { api, download } from "../lib/api";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import type { PlanDay } from "../lib/types";
import { lessonHref, type LearnIndex } from "../lib/learn";
import { ErrorBox, Loading, Meter, fmtTime, useAsync } from "../components/ui";
import { Heatmap, ScoreBars, StudyBars } from "../components/Charts";
import { IconDownload, StatusMark } from "../components/icons";

const ROUND_SHORT: Record<string, string> = { aptitude: "Aptitude", technical_mcq: "Tech MCQ", coding: "Coding", system_design: "Design", technical_interview: "Tech Interview", managerial: "Managerial", hr: "HR", final_mock: "Final mock" };

export function readinessStatus(score: number) {
  return score >= 80 ? <StatusMark kind="good">{t("ready")}</StatusMark> : score >= 55 ? <StatusMark kind="warn">Getting close</StatusMark> : <StatusMark kind="bad">{t("needs_practice")}</StatusMark>;
}

export default function Dashboard() {
  useLang();
  const { goal, loading: authLoading } = useAuth();
  const nav = useNavigate();
  const d = useAsync(() => (goal ? api(`/goals/${goal.id}/dashboard`) : Promise.resolve(null)), [goal?.id]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  if (authLoading) return <Loading />;
  if (!goal) return <Navigate to="/onboarding" replace />;
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const data = d.data!;

  const start = async (body: any) => {
    setBusy(true);
    setErr(null);
    try {
      const r = await api("/sessions", { body: { goalId: goal.id, ...body } });
      nav(`/session/${r.session.id}`);
    } catch (e) {
      setErr(e);
      setBusy(false);
    }
  };

  if (!data.placed_level) {
    return (
      <div className="stack lg">
        <div className="page-head">
          <div>
            <h1>Welcome{goal.company_name ? ` — let's get you ready for ${goal.company_name}` : ""}</h1>
            <p className="muted">One step before your plan: a 15-minute diagnostic to find your starting level.</p>
          </div>
        </div>
        <div className="card">
          <h2>{t("take_diagnostic")}</h2>
          <p className="muted">About 13 adaptive questions: aptitude, core technical MCQs, two short interview questions and one HR question.</p>
          <button className="btn primary" disabled={busy} onClick={() => (data.active_session?.kind === "diagnostic" ? nav(`/session/${data.active_session.id}`) : start({ kind: "diagnostic" }))}>
            {data.active_session?.kind === "diagnostic" ? t("continue") : t("start")}
          </button>
          <ErrorBox error={err} />
        </div>
      </div>
    );
  }

  const level = data.roadmap.find((l: any) => l.level === Math.max(...data.roadmap.filter((x: any) => x.available).map((x: any) => x.level)));
  const currentLevel = data.roadmap.find((l: any) => l.available && !l.completed) ?? level;
  const nextCell = currentLevel?.cells.find((c: any) => c.status === "unlocked");
  const target = data.target_readiness;
  const todayTasks: PlanDay["tasks"] = data.today?.tasks ?? [];
  const todayDone = todayTasks.filter((x) => x.done).length;

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{t("dashboard")}</h1>
          <p className="muted">
            {goal.mode === "jd" ? `${goal.jd_title ?? "Role"} at ${goal.jd_company ?? goal.company_name}` : goal.role_label} · {goal.company_label} · placed at {data.placed_label}
          </p>
        </div>
        <button className="btn" onClick={() => download(`/goals/${goal.id}/report.pdf`, "interviewforge-progress.pdf").catch(setErr)}>
          <IconDownload /> {t("download_pdf")}
        </button>
      </div>
      <ErrorBox error={err} />
      {data.replanned?.changed && (
        <div className="callout warn small">
          You missed {data.replanned.missedDays} day{data.replanned.missedDays === 1 ? "" : "s"} — we moved the unfinished tasks forward and re-balanced your plan. <Link to="/plan">See plan</Link>
        </div>
      )}

      {data.active_session && (
        <div className="callout row between">
          <span>
            You have an unfinished {data.active_session.kind === "practice" ? "practice session" : ROUND_SHORT[data.active_session.round_key] ?? "session"} from {fmtTime(data.active_session.started_at)}.
          </span>
          <Link className="btn sm primary" to={`/session/${data.active_session.id}`}>
            {t("continue")}
          </Link>
        </div>
      )}

      <div className="grid cols-4">
        <div className="card stat">
          <span className="label">
            {t("readiness")} · {target?.label}
          </span>
          <span className="value">
            {target?.score ?? 0}
            <small>%</small>
          </span>
          {readinessStatus(target?.score ?? 0)}
        </div>
        {data.jd_readiness ? (
          <div className="card stat">
            <span className="label">JD readiness · {data.jd_readiness.company}</span>
            <span className="value">
              {data.jd_readiness.score}
              <small>%</small>
            </span>
            <span className="small faint">
              rounds {data.jd_readiness.rounds_component}% · skills {data.jd_readiness.skills_component}%
            </span>
          </div>
        ) : (
          <div className="card stat">
            <span className="label">Current level</span>
            <span className="value" style={{ fontSize: "1.4rem", paddingTop: 6 }}>
              {currentLevel?.label}
            </span>
            <span className="small faint">{currentLevel?.cells.filter((c: any) => c.status === "passed").length} of {currentLevel?.cells.length} rounds passed</span>
          </div>
        )}
        <div className="card stat">
          <span className="label">{t("streak")}</span>
          <span className="value">
            {data.study.streak.current}
            <small> days</small>
          </span>
          <span className="small faint">best {data.study.streak.longest}</span>
        </div>
        <div className="card stat">
          <span className="label">{t("today")}</span>
          <span className="value">
            {data.study.today_minutes}
            <small> / {data.study.daily_goal_minutes} min</small>
          </span>
          <Meter value={(data.study.today_minutes / data.study.daily_goal_minutes) * 100} label="Today's study time vs goal" />
        </div>
      </div>

      <div className="grid cols-2">
        <div className="card">
          <div className="card-head">
            <h3>Today's checklist</h3>
            <Link to="/plan" className="small">
              Full plan
            </Link>
          </div>
          {todayTasks.length ? (
            <>
              <div className="small muted" style={{ marginBottom: 8 }}>
                {todayDone} of {todayTasks.length} done
              </div>
              {todayTasks.slice(0, 6).map((tk) => (
                <div key={tk.id} className={`task${tk.done ? " done" : ""}`}>
                  <span aria-hidden="true">{tk.done ? "☑" : "☐"}</span>
                  <div>
                    <div className="title">{tk.title}</div>
                    <div className="tiny faint">{tk.minutes} min</div>
                  </div>
                </div>
              ))}
            </>
          ) : (
            <p className="muted">Nothing scheduled today — try a practice session.</p>
          )}
        </div>
        <div className="card">
          <div className="card-head">
            <h3>Up next</h3>
            <Link to="/rounds" className="small">
              All rounds
            </Link>
          </div>
          {nextCell ? (
            <div className="stack">
              <div>
                <div style={{ fontWeight: 600 }}>{nextCell.label}</div>
                <div className="small muted">
                  {currentLevel.label} · pass mark {nextCell.pass_mark}% {nextCell.attempts ? `· best so far ${Math.round(nextCell.best)}%` : ""}
                </div>
              </div>
              <div className="row">
                <button className="btn primary" disabled={busy} onClick={() => start(nextCell.round_key === "final_mock" ? { kind: "final_mock", level: currentLevel.level } : { kind: "round", roundKey: nextCell.round_key, level: currentLevel.level })}>
                  {nextCell.attempts ? t("retake") : t("start")} assessed round
                </button>
                {nextCell.round_key !== "final_mock" && (
                  <button className="btn" disabled={busy} onClick={() => start({ kind: "practice", roundKey: nextCell.round_key, level: currentLevel.level })}>
                    {t("practice")} first
                  </button>
                )}
              </div>
            </div>
          ) : (
            <p className="muted">Every round at your level is passed — open the roadmap for the next level.</p>
          )}
        </div>
      </div>

      <div className="grid cols-2">
        <div className="card">
          <div className="card-head">
            <h3>Round scores — {currentLevel?.label}</h3>
          </div>
          <ScoreBars items={currentLevel.cells.filter((c: any) => c.round_key !== "final_mock").map((c: any) => ({ label: ROUND_SHORT[c.round_key], value: c.best, pass: c.pass_mark, status: c.status, attempts: c.attempts }))} />
        </div>
        <div className="card">
          <div className="card-head">
            <h3>{t("study_time")} — last 14 days</h3>
            <span className="small faint">{data.study.last14.reduce((a: number, x: any) => a + x.minutes, 0)} min total</span>
          </div>
          <StudyBars days={data.study.last14} goal={data.study.daily_goal_minutes} />
        </div>
      </div>

      <WeakAreas />

      <div className="card">
        <div className="card-head">
          <h3>Topic heatmap</h3>
          <span className="small faint">Weak and overdue topics come back more often in practice</span>
        </div>
        <Heatmap rows={data.heatmap} />
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Readiness by company type</h3>
          <table>
            <tbody>
              {data.readiness.map((r: any) => (
                <tr key={r.company_type}>
                  <td>{r.label}</td>
                  <td style={{ width: "40%" }}>
                    <Meter value={r.score} label={`${r.label} readiness`} />
                  </td>
                  <td className="num mono">{r.score}%</td>
                  <td>{readinessStatus(r.score)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>Recent sessions</h3>
          {data.recent_sessions.length ? (
            <table>
              <tbody>
                {data.recent_sessions.map((s: any) => (
                  <tr key={s.id}>
                    <td>
                      <Link to={s.status === "active" ? `/session/${s.id}` : `/report/${s.id}`}>{s.kind === "diagnostic" ? "Diagnostic" : s.kind === "final_mock" ? "Final mock" : ROUND_SHORT[s.round_key]}</Link>
                      <div className="tiny faint">
                        {s.kind === "practice" ? "practice · " : ""}
                        {fmtTime(s.started_at)}
                      </div>
                    </td>
                    <td className="num mono">{s.score != null ? `${Math.round(s.score)}%` : "—"}</td>
                    <td className="small">{s.status === "active" ? "In progress" : s.verdict ?? s.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="muted">No sessions yet.</p>
          )}
          <p className="tiny faint" style={{ marginTop: 10, marginBottom: 0 }}>
            Free tier today: {data.limits.questions_today}/{data.limits.questions_per_day} questions · AI feedback {Math.min(100, Math.round((data.limits.ai_tokens_today / data.limits.ai_tokens_per_day) * 100))}% used
          </p>
        </div>
      </div>
    </div>
  );
}

/** The student's weakest subtopics, each linked to the lesson section that teaches it. */
function WeakAreas() {
  const d = useAsync(() => api<LearnIndex>("/learn"), []);
  const weak = d.data?.weak_subtopics ?? [];
  if (!weak.length) return null;
  return (
    <div className="card">
      <div className="card-head">
        <h3>Weak areas — revise these</h3>
        <Link to="/learn" className="small">
          All lessons
        </Link>
      </div>
      <ul className="learn-weak">
        {weak.slice(0, 6).map((w) => (
          <li key={`${w.slug}|${w.subtopic}`}>
            <Link to={lessonHref(w.slug, w.section)}>
              <strong>{w.section ?? w.subtopic}</strong>
              <span className="muted"> · {w.topic}</span>
            </Link>
            <span className="small learn-acc bad">
              {Math.round(w.accuracy * 100)}% of {w.answers}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
