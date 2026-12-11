import { useState } from "react";
import { api } from "../lib/api";
import { getLang, t } from "../lib/i18n";
import type { Evaluation, Turn } from "../lib/types";
import { IconCheck, IconFlag, IconX, IconAlert } from "./icons";
import { Rich } from "./Prompt";
import { ErrorBox, toast } from "./ui";
import { Link } from "react-router-dom";
import { lessonHref, matchSection, topicSlug, useLessons } from "../lib/learn";

const LANGS = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "te", label: "తెలుగు" },
  { code: "ta", label: "தமிழ்" },
  { code: "kn", label: "ಕನ್ನಡ" },
  { code: "mr", label: "मराठी" },
  { code: "bn", label: "বাংলা" },
];

export function VerdictBadge({ v, ungraded }: { v: Evaluation["verdict"]; ungraded?: boolean }) {
  if (ungraded) return <span className="chip">Not scored</span>;
  const Icon = v === "correct" ? IconCheck : v === "partial" ? IconAlert : IconX;
  return (
    <span className={`verdict ${v}`}>
      <Icon /> {t(v)}
    </span>
  );
}

function ReportWrong({ questionId }: { questionId: string }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("wrong_answer");
  const [details, setDetails] = useState("");
  const [err, setErr] = useState<unknown>(null);
  if (!open)
    return (
      <button className="btn sm ghost" onClick={() => setOpen(true)}>
        <IconFlag /> {t("report_wrong")}
      </button>
    );
  return (
    <div className="card flat tight stack" style={{ marginTop: 8 }}>
      <select value={reason} onChange={(e) => setReason(e.target.value)} aria-label="Reason">
        <option value="wrong_answer">The answer or explanation is wrong</option>
        <option value="unclear">The question is unclear</option>
        <option value="outdated">It's outdated</option>
        <option value="duplicate">I've seen this question already</option>
        <option value="offensive">It's inappropriate</option>
        <option value="other">Something else</option>
      </select>
      <textarea style={{ minHeight: 70 }} value={details} onChange={(e) => setDetails(e.target.value)} placeholder="What's wrong? (optional)" />
      <ErrorBox error={err} />
      <div className="row">
        <button
          className="btn sm primary"
          onClick={async () => {
            try {
              await api(`/questions/${questionId}/flag`, { body: { reason, details } });
              toast("Thanks — our team will review it.");
              setOpen(false);
            } catch (e) {
              setErr(e);
            }
          }}
        >
          Send report
        </button>
        <button className="btn sm ghost" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
    </div>
  );
}

export function Feedback({ turn, ev }: { turn: Turn; ev: Evaluation }) {
  const [lang, setLang] = useState(getLang() === "en" ? "en" : getLang());
  const [tr, setTr] = useState<Record<string, string> | null>(null);
  const [trErr, setTrErr] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const x = (key: string, fallback: string) => (tr?.[key] ? tr[key] : fallback);
  const e = ev.explanation;

  const translate = async (code: string) => {
    setLang(code);
    setTrErr(null);
    if (code === "en") return setTr(null);
    setBusy(true);
    try {
      setTr((await api(`/turns/${turn.id}/translate`, { body: { lang: code } })).fields);
    } catch (err) {
      setTrErr(err);
      setTr(null);
    } finally {
      setBusy(false);
    }
  };

  const isCode = turn.qtype === "code";
  const scoreKeys = (["accuracy", "depth", "communication", "confidence"] as const).filter((k) => !(turn.qtype === "mcq" && k === "communication"));

  return (
    <div className="card stack" aria-live="polite">
      <div className="row between">
        <VerdictBadge v={ev.verdict} ungraded={ev.ungraded} />
        <div className="row">
          <label className="row small muted" style={{ gap: 6 }}>
            {t("explain_in")}
            <select value={lang} onChange={(e) => translate(e.target.value)} style={{ width: "auto", minHeight: 32, padding: "4px 8px" }}>
              {LANGS.map((l) => (
                <option key={l.code} value={l.code}>
                  {l.label}
                </option>
              ))}
            </select>
          </label>
          {busy && <span className="spinner" aria-label="Translating" />}
        </div>
      </div>
      {trErr ? <div className="callout warn small">{(trErr as Error).message}</div> : null}
      {ev.late && <div className="callout warn small">Submitted after the time limit — not counted.</div>}
      {ev.interviewer_reaction && (
        <div className="bubble small">
          <strong>{turn.persona.name}:</strong> {ev.interviewer_reaction}
        </div>
      )}

      {!ev.ungraded && <div className="scores">
        {scoreKeys.map((k) => (
          <div className="score-box" key={k}>
            <div className="tiny muted">{t(k)}</div>
            <div className="n">
              {ev.scores[k].toFixed(ev.scores[k] % 1 ? 1 : 0)}
              <span className="faint small">/10</span>
            </div>
          </div>
        ))}
      </div>}

      {ev.tests && (
        <div className="small">
          Tests: <strong>{ev.tests.passed}/{ev.tests.total}</strong> passed{ev.tests.compile_error ? ` — ${ev.tests.compile_error.split("\n")[0]}` : ""}
        </div>
      )}

      <div className="callout">
        <div className="small" style={{ fontWeight: 600 }}>{t("improve")}</div>
        <div>{x("improvement", ev.improvement)}</div>
      </div>

      <details className="section" open>
        <summary>{t("model_answer")}</summary>
        <div>
          <Rich text={x("model_answer", ev.model_answer)} />
          {ev.key_points_missed && ev.key_points_missed.length > 0 && (
            <div className="small" style={{ marginTop: 8 }}>
              <span className="muted">Points you missed:</span>
              <ul className="tight">
                {ev.key_points_missed.map((p) => (
                  <li key={p}>{p}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </details>

      {(e.concept || e.why) && (
        <details className="section" open>
          <summary>{t("explanation")}</summary>
          <div className="stack">
            {e.concept && (
              <div>
                <strong className="small">Concept</strong>
                <div>{x("concept", e.concept)}</div>
              </div>
            )}
            {e.why && (
              <div>
                <strong className="small">{t("why")}</strong>
                <div>{x("why", e.why)}</div>
              </div>
            )}
          </div>
        </details>
      )}
      {(isCode || e.brute_force || e.optimal) && (e.brute_force || e.optimal || e.complexity) && (
        <details className="section">
          <summary>{t("brute_vs_optimal")}</summary>
          <div className="stack small">
            {e.brute_force && (
              <div>
                <strong>Brute force:</strong> {x("brute_force", e.brute_force)}
              </div>
            )}
            {e.optimal && (
              <div>
                <strong>Optimal:</strong> {x("optimal", e.optimal)}
              </div>
            )}
            {e.complexity && (
              <div>
                <strong>Complexity:</strong> <span className="mono">{e.complexity}</span>
              </div>
            )}
          </div>
        </details>
      )}
      {e.common_mistakes?.length > 0 && (
        <details className="section">
          <summary>{t("mistakes")}</summary>
          <div>
            <ul className="tight">
              {e.common_mistakes.map((m, i) => (
                <li key={i}>{x(`mistake_${i}`, m)}</li>
              ))}
            </ul>
          </div>
        </details>
      )}
      {e.edge_cases?.length > 0 && (
        <details className="section">
          <summary>{t("edge_cases")}</summary>
          <div>
            <ul className="tight">
              {e.edge_cases.map((m, i) => (
                <li key={i}>{x(`edge_${i}`, m)}</li>
              ))}
            </ul>
          </div>
        </details>
      )}
      {ev.phrasing_tip && (
        <details className="section">
          <summary>{t("how_to_say")}</summary>
          <div>{x("phrasing_tip", ev.phrasing_tip)}</div>
        </details>
      )}
      {ev.verdict !== "correct" && !ev.ungraded && <LearnLink topic={turn.topic} subtopic={turn.question?.subtopic} />}
      <div className="row between">
        <span className="tiny faint">{ev.source === "ai" ? "Evaluated by AI · may contain mistakes" : "Scored by rubric (AI feedback unavailable right now)"}</span>
        {turn.question && <ReportWrong questionId={turn.question.id} />}
      </div>
    </div>
  );
}

/** After a wrong or partial answer: open the lesson section that teaches this subtopic. */
function LearnLink({ topic, subtopic }: { topic: string; subtopic?: string }) {
  const lessons = useLessons();
  const slug = topicSlug(topic);
  const sections = lessons?.get(slug);
  if (!sections) return null;
  const section = matchSection(sections, subtopic);
  return (
    <div className="callout small row between" style={{ flexWrap: "wrap", gap: 8 }}>
      <span>
        Not sure about this? Revise <strong>{section ?? topic}</strong> in the lesson.
      </span>
      <Link to={lessonHref(slug, section)} className="btn sm" target="_blank" rel="noopener">
        Open lesson
      </Link>
    </div>
  );
}
