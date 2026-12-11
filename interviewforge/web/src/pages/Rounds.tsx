import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import type { Catalog } from "../lib/types";
import { ErrorBox, Loading, useAsync } from "../components/ui";
import { StatusMark } from "../components/icons";

export default function Rounds() {
  useLang();
  const { goal } = useAuth();
  const nav = useNavigate();
  const d = useAsync(() => (goal ? Promise.all([api(`/goals/${goal.id}/dashboard`), api<Catalog>("/catalog")]) : Promise.resolve(null)), [goal?.id]);
  const [err, setErr] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (!goal) return <Navigate to="/onboarding" replace />;
  if (d.loading && !d.data) return <Loading />;
  if (d.error) return <ErrorBox error={d.error} retry={d.reload} />;
  const [dash, cat] = d.data!;
  const roundInfo = Object.fromEntries(cat.rounds.map((r) => [r.key, r]));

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

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>{t("rounds")}</h1>
          <p className="muted">Clear each round at the pass mark to unlock the next. Practice is untimed and doesn't affect unlocking.</p>
        </div>
      </div>
      {!cat.ai.configured && (
        <div className="callout small">AI interviewer is offline on this server — rounds use the curated question bank with rubric-based scoring. Everything still works; feedback is less personalised.</div>
      )}
      <ErrorBox error={err} />
      {!dash.placed_level && (
        <div className="card row between">
          <span>Take the diagnostic to unlock your starting level.</span>
          <button className="btn primary" disabled={busy} onClick={() => start({ kind: "diagnostic" })}>
            {t("take_diagnostic")}
          </button>
        </div>
      )}
      <div className="roadmap">
        {dash.roadmap.map((lvl: any) => (
          <section key={lvl.level} className={`level${lvl.available ? "" : " locked"}`} aria-label={lvl.label}>
            <div className="row between">
              <h2 style={{ margin: 0 }}>
                {lvl.level}. {lvl.label}
              </h2>
              {lvl.completed ? <StatusMark kind="good">Level complete</StatusMark> : !lvl.available ? <StatusMark kind="neutral">{t("locked")}</StatusMark> : null}
            </div>
            <div className="rounds">
              {lvl.cells.map((c: any) => {
                const info = roundInfo[c.round_key];
                return (
                  <div key={c.round_key} className={`round-tile ${c.status}`}>
                    <div className="name">{info?.short ?? c.label}</div>
                    <div className="tiny muted">
                      {c.round_key === "final_mock" ? "Full hiring loop" : `${info?.persona.name} · ${info?.time_limit_min} min`}
                    </div>
                    <div className="small">
                      {c.status === "passed" ? (
                        <StatusMark kind="good">
                          {t("passed")} · {Math.round(c.best)}%
                        </StatusMark>
                      ) : c.status === "locked" ? (
                        <span className="faint tiny">{c.reason}</span>
                      ) : c.attempts ? (
                        <StatusMark kind="warn">Best {Math.round(c.best)}% · need {c.pass_mark}%</StatusMark>
                      ) : (
                        <span className="faint tiny">Pass mark {c.pass_mark}%</span>
                      )}
                    </div>
                    {c.status !== "locked" && (
                      <div className="row" style={{ gap: 6 }}>
                        <button
                          className={`btn sm${c.status === "unlocked" ? " primary" : ""}`}
                          disabled={busy}
                          onClick={() => start(c.round_key === "final_mock" ? { kind: "final_mock", level: lvl.level } : { kind: "round", roundKey: c.round_key, level: lvl.level })}
                        >
                          {c.attempts ? t("retake") : t("start")}
                        </button>
                        {c.round_key !== "final_mock" && (
                          <button className="btn sm ghost" disabled={busy} onClick={() => start({ kind: "practice", roundKey: c.round_key, level: lvl.level })}>
                            {t("practice")}
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
