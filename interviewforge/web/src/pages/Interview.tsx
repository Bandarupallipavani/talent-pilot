import { useCallback, useEffect, useMemo, useRef, useState, type ClipboardEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, ApiError, local } from "../lib/api";
import { t, useLang } from "../lib/i18n";
import type { Evaluation, RunResult, SessionView, Turn } from "../lib/types";
import { CodeEditor, TestResults } from "../components/CodeEditor";
import { Feedback, VerdictBadge } from "../components/Feedback";
import { Rich } from "../components/Prompt";
import { SpeakButton, VoiceButton } from "../components/Voice";
import { ErrorBox, Loading, toast } from "../components/ui";
import { IconClock } from "../components/icons";

const DESIGN_TEMPLATE = "Requirements (functional / non-functional):\n- \n\nScale estimates:\n- \n\nAPI:\n- \n\nData model:\n- \n\nHigh-level design (components and how requests flow):\n- \n\nBottlenecks, failure modes & trade-offs:\n- \n";

function useCountdown(deadline: number | null) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    if (!deadline) return;
    const i = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(i);
  }, [deadline]);
  return deadline ? Math.max(0, Math.floor((deadline - now) / 1000)) : null;
}
const mmss = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

function starterCode(turn: Turn, lang: "python" | "javascript") {
  return turn.question?.code?.signature?.[lang] ?? "";
}

export default function Interview() {
  useLang();
  const { id } = useParams();
  const nav = useNavigate();
  const [view, setView] = useState<SessionView | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [current, setCurrent] = useState<Turn | null>(null);
  const [result, setResult] = useState<{ turn: Turn; ev: Evaluation; next: Turn | null; finished: boolean } | null>(null);
  const [answer, setAnswer] = useState("");
  const [choice, setChoice] = useState<number | null>(null);
  const [confidence, setConfidence] = useState<"sure" | "unsure" | "guess">("unsure");
  const [lang, setLangCode] = useState<"python" | "javascript">(local.get("if:codeLang", "python"));
  const [voiceUsed, setVoiceUsed] = useState(false);
  const [run, setRun] = useState<RunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [busy, setBusy] = useState(false);
  const [warn, setWarn] = useState<string | null>(null);
  const lastSaved = useRef("");

  const load = useCallback(async () => {
    try {
      const v = await api<SessionView>(`/sessions/${id}`);
      setView(v);
      setCurrent(v.current);
      if (v.session.status !== "active") nav(`/report/${id}`, { replace: true });
    } catch (e) {
      setError(e);
    }
  }, [id, nav]);
  useEffect(() => {
    load();
  }, [load]);

  const session = view?.session;
  const assessed = Boolean(session?.assessed);
  const remaining = useCountdown(session?.deadline ?? null);

  // Restore the draft for the current question (server draft → local copy → starter code)
  useEffect(() => {
    if (!current) return;
    const saved = local.get<string | null>(`if:draft:${current.id}`, null);
    const initial = saved ?? current.draft ?? (current.qtype === "code" ? starterCode(current, lang) : current.qtype === "design" ? DESIGN_TEMPLATE : "");
    setAnswer(initial);
    lastSaved.current = current.draft ?? "";
    setChoice(null);
    setConfidence("unsure");
    setRun(null);
    setVoiceUsed(false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [current?.id]);

  // Autosave: every keystroke locally, every few seconds to the server
  useEffect(() => {
    if (!current || current.qtype === "mcq") return;
    local.set(`if:draft:${current.id}`, answer);
    const tmr = setTimeout(() => {
      if (answer === lastSaved.current) return;
      api(`/sessions/${id}/draft`, { method: "PUT", body: { turnId: current.id, draft: answer } })
        .then(() => (lastSaved.current = answer))
        .catch(() => {});
    }, 2500);
    return () => clearTimeout(tmr);
  }, [answer, current, id]);

  // Anti-cheating basics for assessed rounds: record tab switches
  useEffect(() => {
    if (!assessed || !session || session.status !== "active") return;
    const onVis = () => {
      if (document.visibilityState === "hidden") {
        api(`/sessions/${id}/integrity`, { body: { event: "tab_switch" } }).catch(() => {});
        setWarn("Leaving the test tab is recorded on your report card.");
      }
    };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, [assessed, session, id]);

  const blockClipboard = (e: ClipboardEvent) => {
    if (!assessed) return;
    e.preventDefault();
    if (e.type === "paste") {
      api(`/sessions/${id}/integrity`, { body: { event: "paste_blocked" } }).catch(() => {});
      setWarn("Pasting is disabled in assessed rounds — type your answer.");
    }
  };

  const submit = useCallback(
    async (opts: { skipped?: boolean } = {}) => {
      if (!current || busy) return;
      setBusy(true);
      setError(null);
      try {
        const body: any = { turnId: current.id, skipped: opts.skipped };
        if (current.qtype === "mcq") Object.assign(body, { choice, confidence });
        else Object.assign(body, { answer, mode: voiceUsed ? "voice" : "text", ...(current.qtype === "code" ? { language: lang } : {}) });
        const r = await api<{ evaluation: Evaluation; next: Turn | null; finished: boolean; session: SessionView["session"] }>(`/sessions/${id}/answer`, { body });
        local.del(`if:draft:${current.id}`);
        setResult({ turn: { ...current, answer }, ev: r.evaluation, next: r.next, finished: r.finished });
        setView((v) => (v ? { ...v, session: r.session, turns: [...v.turns.filter((x) => x.id !== current.id), { ...current, evaluation: r.evaluation, answered_at: new Date().toISOString() }] } : v));
        window.scrollTo({ top: 0, behavior: "smooth" });
      } catch (e) {
        if (e instanceof ApiError && e.code === "already_answered") await load();
        setError(e);
      } finally {
        setBusy(false);
      }
    },
    [current, busy, choice, confidence, answer, voiceUsed, lang, id, load],
  );

  // Time's up: submit whatever is there (server also enforces the deadline)
  const autoSubmitted = useRef(false);
  useEffect(() => {
    if (remaining === 0 && current && !result && !autoSubmitted.current) {
      autoSubmitted.current = true;
      toast("Time's up — submitting.");
      submit({ skipped: current.qtype === "mcq" ? choice == null : !answer.trim() });
    }
  }, [remaining, current, result, submit, choice, answer]);

  const goNext = () => {
    if (!result) return;
    if (result.finished) return nav(`/report/${id}`);
    setCurrent(result.next);
    setResult(null);
    window.scrollTo({ top: 0 });
  };

  const runTests = async () => {
    if (!current) return;
    setRunning(true);
    try {
      setRun(await api<RunResult>(`/sessions/${id}/run`, { body: { turnId: current.id, code: answer, language: lang } }));
    } catch (e) {
      setError(e);
    } finally {
      setRunning(false);
    }
  };

  const endRound = async () => {
    if (!confirmEnd.current) {
      confirmEnd.current = true;
      setWarn(assessed ? "Click 'End' again to finish now. Unanswered questions score zero." : "Click 'End' again to stop this practice session.");
      return;
    }
    await api(`/sessions/${id}/end`, { body: {} }).catch(() => {});
    nav(assessed ? `/report/${id}` : "/rounds");
  };
  const confirmEnd = useRef(false);

  const answered = useMemo(() => (view?.turns ?? []).filter((x) => x.evaluation), [view]);

  if (error && !view) return <div className="main"><ErrorBox error={error} retry={load} /></div>;
  if (!view || !session) return <Loading text="Joining the interview room…" />;

  const shown = result?.turn ?? current;
  const roundLabel = shown?.round_key?.replace(/_/g, " ") ?? "";
  const kindLabel = session.kind === "subject" ? `${t("subjects")} · ${session.subject?.label ?? ""}` : session.kind === "diagnostic" ? t("diagnostic") : session.kind === "final_mock" ? "Final mock — full hiring loop" : session.kind === "practice" ? `${t("practice")} · ${roundLabel}` : roundLabel;

  return (
    <div className="main" style={{ maxWidth: 1240, margin: "0 auto" }}>
      <div className="room-head">
        <div className="row">
          <Link to="/rounds" className="btn sm ghost">
            ←
          </Link>
          <div>
            <div style={{ fontWeight: 650, textTransform: "capitalize" }}>{kindLabel}</div>
            <div className="small muted">
              {session.level_label} · question {Math.min(session.progress.asked, session.progress.total)} of {session.progress.total}
              {assessed ? " · assessed" : " · untimed practice"}
            </div>
          </div>
        </div>
        <div className="row">
          {remaining != null && (
            <span className={`chip timer${remaining < 60 ? " low" : ""}`} aria-live={remaining < 60 ? "assertive" : "off"}>
              <IconClock /> {t("time_left")} {mmss(remaining)}
            </span>
          )}
          <button className="btn sm" onClick={endRound}>
            End
          </button>
        </div>
      </div>
      {warn && (
        <div className="callout warn small" style={{ marginBottom: 12 }}>
          {warn}
        </div>
      )}

      <div className="room">
        <div className="stack lg">
          {shown ? (
            <>
              <div className="persona">
                <div className="avatar" aria-hidden="true">
                  {shown.persona.name
                    .split(" ")
                    .map((p) => p[0])
                    .join("")
                    .slice(0, 2)}
                </div>
                <div>
                  <div style={{ fontWeight: 600 }}>{shown.persona.name}</div>
                  <div className="tiny muted">{shown.persona.title}</div>
                </div>
              </div>
              {shown.intro && <div className="bubble">{shown.intro}</div>}

              <div className={`card qcard${assessed ? " no-copy" : ""}`} onCopy={blockClipboard} onCut={blockClipboard} onContextMenu={(e) => assessed && e.preventDefault()}>
                <div className="row" style={{ marginBottom: 8 }}>
                  {shown.kind === "follow_up" && <span className="chip accent">Follow-up</span>}
                  <span className="chip">{shown.topic}</span>
                  <span className="chip">{shown.level_label}</span>
                  {shown.personalized && <span className="chip accent">From your {shown.personalized === "jd" ? "job description" : "resume"}</span>}
                  {shown.question?.companies?.includes("most-asked") && <span className="chip accent">Most asked</span>}
                  {shown.question?.companies?.filter((c) => !["service", "product", "startup", "top-tier", "most-asked"].includes(c)).map((c) => (
                    <span className="chip" key={c}>
                      Asked at {c}
                      {shown.question?.year_asked ? ` (${shown.question.year_asked})` : ""}
                    </span>
                  ))}
                  <span style={{ marginLeft: "auto" }}>
                    <SpeakButton text={(shown.intro ? shown.intro + " " : "") + shown.prompt} />
                  </span>
                </div>
                <Rich className="prompt" text={shown.prompt} />
                {shown.question?.code && (
                  <div className="small" style={{ marginTop: 10 }}>
                    <div className="muted">Examples</div>
                    <ul className="tight mono small">
                      {shown.question.code.sample_tests.slice(0, 3).map((x, i) => (
                        <li key={i}>
                          {JSON.stringify(x.input)} → {JSON.stringify(x.expected)}
                        </li>
                      ))}
                    </ul>
                    <div className="faint tiny">{shown.question.code.total_tests} tests in total, some hidden.</div>
                  </div>
                )}

                {/* ---- answer area ---- */}
                {!result && current && (
                  <div className="stack" style={{ marginTop: 16 }}>
                    {current.qtype === "mcq" && current.question?.options && (
                      <>
                        <div className="options" role="radiogroup" aria-label="Options">
                          {current.question.options.map((o, i) => (
                            <button key={i} type="button" role="radio" aria-checked={choice === i} className="option" onClick={() => setChoice(i)}>
                              <span className="key">{String.fromCharCode(65 + i)}</span>
                              <Rich text={o} />
                            </button>
                          ))}
                        </div>
                        <div className="row small">
                          <span className="muted">How sure are you?</span>
                          <div className="seg" role="group" aria-label="Confidence">
                            {(["sure", "unsure", "guess"] as const).map((c) => (
                              <button key={c} type="button" aria-pressed={confidence === c} onClick={() => setConfidence(c)}>
                                {t(c)}
                              </button>
                            ))}
                          </div>
                        </div>
                      </>
                    )}
                    {current.qtype === "code" && (
                      <>
                        <CodeEditor
                          value={answer}
                          onChange={setAnswer}
                          language={lang}
                          onLanguage={(l) => {
                            local.set("if:codeLang", l);
                            if (!answer.trim() || answer === starterCode(current, lang)) setAnswer(starterCode(current, l));
                            setLangCode(l);
                          }}
                          onRun={runTests}
                          running={running}
                          blockPaste={assessed}
                          onPasteBlocked={() => {
                            api(`/sessions/${id}/integrity`, { body: { event: "paste_blocked" } }).catch(() => {});
                            setWarn("Pasting is disabled in assessed rounds — type your solution.");
                          }}
                        />
                        <TestResults run={run} />
                      </>
                    )}
                    {current.qtype !== "mcq" && current.qtype !== "code" && (
                      <>
                        <textarea
                          aria-label={t("your_answer")}
                          value={answer}
                          onChange={(e) => setAnswer(e.target.value)}
                          onPaste={blockClipboard}
                          onDrop={(e) => assessed && e.preventDefault()}
                          placeholder={current.qtype === "behavioral" ? "Tip: Situation → Task → Action → Result. Be specific and end with a measurable outcome." : "Explain your answer as you would out loud in the interview."}
                          style={{ minHeight: current.qtype === "design" ? 320 : 170, fontFamily: current.qtype === "design" ? "var(--mono)" : undefined, fontSize: current.qtype === "design" ? 13 : undefined }}
                        />
                        <div className="row between small">
                          <VoiceButton
                            onText={(s) => {
                              setVoiceUsed(true);
                              setAnswer((a) => (a ? a.trimEnd() + " " : "") + s);
                            }}
                          />
                          <span className="faint tiny">{(answer.match(/\S+/g) ?? []).length} words · autosaved</span>
                        </div>
                      </>
                    )}
                    <ErrorBox error={error} />
                    <div className="row">
                      <button className="btn primary" onClick={() => submit()} disabled={busy || (current.qtype === "mcq" ? choice == null : !answer.trim())}>
                        {busy ? (current.qtype === "code" ? "Running all tests…" : "Evaluating…") : t("submit")}
                      </button>
                      <button className="btn ghost" onClick={() => submit({ skipped: true })} disabled={busy}>
                        {t("skip")}
                      </button>
                    </div>
                  </div>
                )}

                {result && result.turn.qtype === "mcq" && result.turn.question?.options && (
                  <div className="options">
                    {result.turn.question.options.map((o, i) => (
                      <div key={i} className={`option${i === result.ev.correct_option ? " correct" : i === result.ev.chosen_option ? " wrong" : ""}`}>
                        <span className="key">{String.fromCharCode(65 + i)}</span>
                        <Rich text={o} />
                      </div>
                    ))}
                  </div>
                )}
                {result && result.turn.qtype !== "mcq" && result.turn.answer && (
                  <details className="section" style={{ marginTop: 12 }}>
                    <summary>{t("your_answer")}</summary>
                    <div>
                      <pre>{result.turn.answer}</pre>
                    </div>
                  </details>
                )}
              </div>

              {result && (
                <>
                  <Feedback turn={result.turn} ev={result.ev} />
                  <div className="row">
                    <button className="btn primary" onClick={goNext} autoFocus>
                      {result.finished ? "See your report card" : result.ev.follow_up ? "Answer the follow-up" : t("next")}
                    </button>
                  </div>
                </>
              )}
            </>
          ) : (
            <div className="card empty-state">
              <p>This session has no open question.</p>
              <Link className="btn primary" to={`/report/${id}`}>
                View report
              </Link>
            </div>
          )}
        </div>

        <aside className="side stack">
          <div className="card tight">
            <div className="small muted">Progress</div>
            <div className="meter" style={{ margin: "8px 0" }}>
              <span style={{ width: `${(answered.filter((a) => a.kind === "main").length / Math.max(1, session.progress.total)) * 100}%` }} />
            </div>
            <div className="history stack" style={{ gap: 4 }}>
              {answered.slice(-10).map((a) => (
                <div className="item row between" key={a.id}>
                  <span className="small">{a.kind === "follow_up" ? "↳ follow-up" : a.topic}</span>
                  {a.evaluation && <VerdictBadge v={a.evaluation.verdict} ungraded={a.evaluation.ungraded} />}
                </div>
              ))}
              {current && !result && <div className="item current small">Now: {current.topic}</div>}
            </div>
          </div>
          {assessed && (
            <div className="card tight small muted">
              {session.kind === "subject"
                ? "Subject test: timed, copy-paste disabled, tab switches recorded. It doesn't affect unlocking — retake it any time."
                : "Assessed round: timed, copy-paste disabled, tab switches recorded. Pass mark unlocks the next round."}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
