import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../lib/api";
import { lessonHref } from "../lib/learn";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import type { SessionView } from "../lib/types";
import { ErrorBox, Loading, Meter, useAsync } from "../components/ui";
import { Feedback, VerdictBadge } from "../components/Feedback";
import { StatusMark } from "../components/icons";
import { Rich } from "../components/Prompt";

const DECISION: Record<string, string> = { strong_hire: "Strong hire", hire: "Hire", lean_no_hire: "Lean no hire", no_hire: "No hire" };

export default function Report() {
  useLang();
  const { id } = useParams();
  const nav = useNavigate();
  const { goal, refreshGoals } = useAuth();
  const v = useAsync(() => api<SessionView>(`/sessions/${id}`), [id]);
  const [open, setOpen] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  if (v.loading && !v.data) return <Loading />;
  if (v.error) return <ErrorBox error={v.error} retry={v.reload} />;
  const { session, turns } = v.data!;
  const r = session.report;
  if (!r)
    return (
      <div className="card empty-state">
        <p>This session hasn't finished yet.</p>
        <Link className="btn primary" to={`/session/${id}`}>
          {t("continue")}
        </Link>
      </div>
    );

  const retake = async (kind: string) => {
    try {
      const res = await api("/sessions", { body: session.kind === "subject" ? { goalId: session.goal_id, kind: "subject", subjectKey: session.subject?.key } : { goalId: session.goal_id, kind, roundKey: session.round_key, level: session.level } });
      nav(`/session/${res.session.id}`);
    } catch (e) {
      setErr(e);
    }
  };

  const title = session.kind === "subject" ? `${session.subject?.label ?? "Subject"} — subject test` : session.kind === "diagnostic" ? "Diagnostic result" : session.kind === "final_mock" ? "Final mock — hiring loop" : `${session.round_key.replace(/_/g, " ")} — report card`;
  const passed = r.passed;

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1 style={{ textTransform: "capitalize" }}>{title}</h1>
          <p className="muted">
            {session.kind === "subject" ? "Subject test" : session.level_label}
            {session.kind === "practice" ? " · practice" : ""} · {r.questions} questions{r.expired ? " · time ran out" : ""}
          </p>
        </div>
        <Link to="/app" className="btn">
          Back to dashboard
        </Link>
      </div>
      <ErrorBox error={err} />

      <div className="grid cols-3">
        <div className="card stat">
          <span className="label">Score</span>
          <span className="value">
            {Math.round(r.score)}
            <small>%</small>
          </span>
          {session.kind !== "diagnostic" && <span className="small faint">pass mark {r.pass_mark}%</span>}
        </div>
        <div className="card stat">
          <span className="label">Verdict</span>
          <span className="value" style={{ fontSize: "1.35rem", paddingTop: 6 }}>
            {session.kind === "diagnostic" ? (
              r.placement.label
            ) : session.kind === "subject" ? (
              <StatusMark kind={passed ? "good" : "warn"}>{session.verdict}</StatusMark>
            ) : session.kind === "final_mock" ? (
              <StatusMark kind={passed ? "good" : "bad"}>{DECISION[r.hiring.decision]}</StatusMark>
            ) : (
              <StatusMark kind={passed ? "good" : "warn"}>{passed ? t("ready") : t("needs_practice")}</StatusMark>
            )}
          </span>
          {r.unlocked && <span className="small">Unlocked: {r.unlocked.label}</span>}
        </div>
        <div className="card">
          <div className="small muted" style={{ marginBottom: 6 }}>
            Skills
          </div>
          {(["accuracy", "depth", "communication", "confidence"] as const).map((k) => (
            <div key={k} className="row" style={{ gap: 8, flexWrap: "nowrap", marginBottom: 4 }}>
              <span className="small" style={{ width: 110 }}>
                {t(k)}
              </span>
              <div style={{ flex: 1 }}>
                <Meter value={(r.dimensions?.[k] ?? 0) * 10} label={t(k)} />
              </div>
              <span className="mono small">{(r.dimensions?.[k] ?? 0).toFixed(1)}</span>
            </div>
          ))}
        </div>
      </div>

      {session.kind === "diagnostic" && (
        <div className="card stack">
          <h3>Where you stand</h3>
          <p>
            You've been placed at <strong>{r.placement.label}</strong>. Your plan ({r.plan?.days} days at {Math.round((r.plan?.daily_minutes ?? 0) / 60)} h/day) starts today.
          </p>
          {r.plan?.warnings?.map((w: string) => (
            <div className="callout warn small" key={w}>
              {w}
            </div>
          ))}
          <div className="row">
            <button
              className="btn primary"
              onClick={async () => {
                await refreshGoals();
                nav("/plan");
              }}
            >
              See my plan
            </button>
            <Link to="/rounds" className="btn">
              Start the first round
            </Link>
          </div>
        </div>
      )}

      {session.kind === "final_mock" && r.hiring && (
        <div className="card stack">
          <h3>Hiring committee</h3>
          <p>{r.hiring.rationale}</p>
          <table>
            <thead>
              <tr>
                <th>Round</th>
                <th>Interviewer</th>
                <th className="num">Score</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {r.rounds.map((x: any) => (
                <tr key={x.round_key}>
                  <td>{x.label}</td>
                  <td>{x.interviewer}</td>
                  <td className="num mono">{x.score}%</td>
                  <td>{x.passed ? <StatusMark kind="good">Cleared</StatusMark> : <StatusMark kind="bad">Below bar</StatusMark>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {r.hiring.blocking_concerns?.length > 0 && (
            <div>
              <strong className="small">Concerns</strong>
              <ul className="tight">
                {r.hiring.blocking_concerns.map((c: string) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}
          {r.hiring.next_steps?.length > 0 && (
            <div>
              <strong className="small">Next steps</strong>
              <ul className="tight">
                {r.hiring.next_steps.map((c: string) => (
                  <li key={c}>{c}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {r.notes?.summary && session.kind !== "diagnostic" && (
        <div className="card stack">
          <h3>Interviewer's summary</h3>
          <p style={{ margin: 0 }}>{r.notes.summary}</p>
          <div className="grid cols-2">
            {r.notes.strengths?.length > 0 && (
              <div>
                <strong className="small">Strengths</strong>
                <ul className="tight">
                  {r.notes.strengths.map((s: string) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
            {r.notes.weak_areas?.length > 0 && (
              <div>
                <strong className="small">To work on</strong>
                <ul className="tight">
                  {r.notes.weak_areas.map((s: string) => (
                    <li key={s}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}

      {r.learn?.length > 0 && (
        <div className="card stack">
          <div className="card-head">
            <h3>Learn what you missed</h3>
            <Link to="/learn" className="small">
              All lessons
            </Link>
          </div>
          <ul className="learn-weak">
            {r.learn.map((l: { slug: string; topic: string; section: string | null; missed: number }) => (
              <li key={`${l.slug}|${l.section ?? ""}`}>
                <Link to={lessonHref(l.slug, l.section)}>
                  <strong>{l.section ?? l.topic}</strong>
                  {l.section && <span className="muted"> · {l.topic}</span>}
                </Link>
                <span className="small learn-acc bad">
                  {l.missed} missed
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {session.kind === "subject" && (
        <div className="card row" style={{ justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
          <span className="muted">
            {r.revision?.length ? `Revise: ${[...new Set(r.revision.map((x: any) => x.concept).filter(Boolean))].slice(0, 2).join(" · ")}` : "Every question answered well — try a harder subject next."}
          </span>
          <div className="row">
            <Link to="/subjects" className="btn">
              All subject tests
            </Link>
            <button className="btn primary" onClick={() => retake("subject")}>
              Take another {session.subject?.label} test
            </button>
          </div>
        </div>
      )}

      {!passed && session.kind === "round" && (
        <div className="card stack">
          <h3>Targeted revision before your retake</h3>
          {r.revision?.length ? (
            <ul className="tight">
              {r.revision.map((x: any, i: number) => (
                <li key={i}>
                  <strong>{x.topic}:</strong> {x.concept || x.prompt}
                  {x.improvement && <div className="small muted">{x.improvement}</div>}
                </li>
              ))}
            </ul>
          ) : null}
          <p className="small muted" style={{ margin: 0 }}>
            {r.retake?.message ?? "Revision tasks were added to today's plan."}
          </p>
          <div className="row">
            <button className="btn" onClick={() => retake("practice")}>
              Practise these topics
            </button>
            <button className="btn primary" onClick={() => retake("round")}>
              Retake with fresh questions
            </button>
          </div>
        </div>
      )}

      {r.topics?.length > 0 && (
        <div className="card">
          <h3>By topic</h3>
          <table>
            <tbody>
              {r.topics.map((x: any) => (
                <tr key={x.topic}>
                  <td>{x.topic}</td>
                  <td style={{ width: "45%" }}>
                    <Meter value={x.score} label={x.topic} />
                  </td>
                  <td className="num mono">{x.score}%</td>
                  <td className="small faint">{x.n} q</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {(r.integrity?.tab_switches > 0 || r.integrity?.paste_blocked > 0) && (
        <div className="callout warn small">
          Integrity notes: {r.integrity.tab_switches} tab switch(es), {r.integrity.paste_blocked} blocked paste attempt(s) during this assessed session.
        </div>
      )}

      <div className="card">
        <h3>Question by question</h3>
        <div className="stack" style={{ gap: 6 }}>
          {turns
            .filter((x) => x.evaluation)
            .map((x) => (
              <div key={x.id} className="card flat tight">
                <button className="row between" style={{ width: "100%", background: "none", border: 0, padding: 0, cursor: "pointer", color: "inherit", font: "inherit", textAlign: "left" }} onClick={() => setOpen(open === x.id ? null : x.id)} aria-expanded={open === x.id}>
                  <span style={{ flex: 1 }}>
                    <span className="tiny faint">
                      {x.kind === "follow_up" ? "Follow-up · " : ""}
                      {x.topic}
                    </span>
                    <div className="small" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: "60ch" }}>
                      {x.prompt}
                    </div>
                  </span>
                  <VerdictBadge v={x.evaluation!.verdict} ungraded={x.evaluation!.ungraded} />
                </button>
                {open === x.id && (
                  <div className="stack" style={{ marginTop: 10 }}>
                    <Rich text={x.prompt} />
                    {x.answer && (
                      <div>
                        <div className="small muted">{t("your_answer")}</div>
                        <pre>{x.answer}</pre>
                      </div>
                    )}
                    <Feedback turn={x} ev={x.evaluation!} />
                  </div>
                )}
              </div>
            ))}
        </div>
      </div>
      {goal && <p className="tiny faint">Scores are produced by automated evaluation and are practice indicators.</p>}
    </div>
  );
}
