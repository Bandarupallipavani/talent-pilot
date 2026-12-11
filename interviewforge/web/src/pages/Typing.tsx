import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";
import { ErrorBox, fmtTime, toast, useAsync } from "../components/ui";

/** Original practice passages (workplace / tech themed, plain ASCII so any keyboard can type them). */
const PASSAGES = [
  { id: "p1", text: "A good bug report saves everyone time. It names the build, lists the exact steps to reproduce the problem, and says what you expected to happen and what actually happened. Attach a screenshot or a log line when you can, and keep each report to a single issue so it can be tracked and closed cleanly." },
  { id: "p2", text: "When a customer writes in, read the whole message before replying. Thank them, restate the problem in your own words, and explain the next step with a clear time frame. If you cannot solve it yourself, hand it to the right team with every detail so the customer never has to repeat the story." },
  { id: "p3", text: "Backups are only useful if you can restore them. Many teams copy data every night but never test a restore until the day they need it, and only then discover a missing table or an expired key. Schedule a practice restore every month and write down how long it took." },
  { id: "p4", text: "Small, frequent changes are easier to review and safer to release than one large change at the end of the month. If something breaks, you know exactly which change caused it, and rolling back takes minutes instead of days. That is why many teams deploy several times a day." },
  { id: "p5", text: "Before a meeting ends, agree on three things: what was decided, who owns each next step, and when the group will check in again. Send a short written summary within the hour. Most confusion after meetings comes from people leaving with different ideas of what was agreed." },
  { id: "p6", text: "Strong passwords are long rather than complicated. A phrase of four or five unrelated words is easier to remember and harder to guess than a short string of symbols. Use a different password for every site, store them in a password manager, and turn on two-step verification wherever it is offered." },
  { id: "p7", text: "Data entry accuracy matters more than raw speed. One wrong digit in an account number or an invoice amount can take hours to trace and correct later. Check names, dates and figures against the source document, and slow down slightly on numbers, where errors are hardest to notice." },
];
const DURATIONS = [60, 120, 180, 300];

type Phase = "ready" | "running" | "done";

export default function Typing() {
  const [duration, setDuration] = useState(60);
  const [pIdx, setPIdx] = useState(() => Math.floor(Math.random() * PASSAGES.length));
  const [typed, setTyped] = useState("");
  const [phase, setPhase] = useState<Phase>("ready");
  const [startedAt, setStartedAt] = useState<number | null>(null);
  const [now, setNow] = useState(Date.now());
  const [result, setResult] = useState<any>(null);
  const [err, setErr] = useState<unknown>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const history = useAsync(() => api<{ results: any[] }>("/typing"), []);

  // Long passages for long tests: append further passages so nobody runs out of text.
  const target = useMemo(() => {
    const parts: string[] = [];
    for (let i = 0; i < Math.max(1, Math.ceil(duration / 60)); i++) parts.push(PASSAGES[(pIdx + i) % PASSAGES.length].text);
    return parts.join(" ");
  }, [pIdx, duration]);

  const elapsed = startedAt ? Math.min(duration, (now - startedAt) / 1000) : 0;
  const stats = useMemo(() => {
    let correct = 0;
    for (let i = 0; i < typed.length; i++) if (typed[i] === target[i]) correct++;
    const errors = typed.length - correct;
    const minutes = Math.max(elapsed, 1) / 60;
    const gross = typed.length / 5 / minutes;
    return { correct, errors, gross, net: Math.max(0, gross - errors / minutes), accuracy: typed.length ? (correct / typed.length) * 100 : 100 };
  }, [typed, target, elapsed]);

  useEffect(() => {
    if (phase !== "running") return;
    const id = setInterval(() => setNow(Date.now()), 200);
    return () => clearInterval(id);
  }, [phase]);

  const finish = async (seconds: number, text = typed) => {
    if (phase === "done") return;
    setPhase("done");
    const secs = Math.max(10, Math.round(seconds));
    let correct = 0;
    for (let i = 0; i < text.length; i++) if (text[i] === target[i]) correct++;
    try {
      const r = await api<any>("/typing", { body: { passage_id: PASSAGES[pIdx].id, seconds: secs, typed_chars: text.length, correct_chars: correct, errors: text.length - correct } });
      if (!r.saved) toast(r.reason);
      setResult(r.result ?? null);
      history.reload();
    } catch (e) {
      setErr(e);
    }
  };

  useEffect(() => {
    if (phase === "running" && elapsed >= duration) finish(duration);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [elapsed, phase]);

  const onChange = (v: string) => {
    if (phase === "done") return;
    if (phase === "ready" && v.length) {
      setPhase("running");
      setStartedAt(Date.now());
      setNow(Date.now());
    }
    const next = v.slice(0, target.length);
    setTyped(next);
    if (next.length === target.length) finish(startedAt ? (Date.now() - startedAt) / 1000 : 10, next);
  };

  const reset = (nextPassage = false) => {
    setTyped("");
    setPhase("ready");
    setStartedAt(null);
    setResult(null);
    setErr(null);
    if (nextPassage) setPIdx((i) => (i + 1) % PASSAGES.length);
    setTimeout(() => inputRef.current?.focus(), 0);
  };

  // Only render a window around the cursor for long passages.
  const winStart = Math.max(0, typed.lastIndexOf(" ", Math.max(0, typed.length - 160)) + 1);
  const view = target.slice(winStart, winStart + 520);

  return (
    <div className="stack lg">
      <div className="page-head">
        <div>
          <h1>Typing speed test</h1>
          <p className="muted">Type the passage exactly, including capitals and punctuation. The timer starts with your first key. Paste is disabled.</p>
        </div>
        <Link to="/subjects" className="btn">
          All subject tests
        </Link>
      </div>
      <ErrorBox error={err} />

      <div className="row between">
        <div className="seg" role="group" aria-label="Duration">
          {DURATIONS.map((d) => (
            <button key={d} aria-pressed={duration === d} disabled={phase === "running"} onClick={() => (setDuration(d), reset())}>
              {d / 60} min
            </button>
          ))}
        </div>
        <div className="row small" aria-live="polite">
          <span className="chip">{Math.ceil(duration - elapsed)}s left</span>
          <span className="chip">{Math.round(stats.net)} WPM</span>
          <span className="chip">{Math.round(stats.accuracy)}% accuracy</span>
        </div>
      </div>

      <div className="card stack" onClick={() => inputRef.current?.focus()}>
        <div className="typing-passage" aria-label="Passage to type">
          {winStart > 0 && <span className="todo">… </span>}
          {view.split("").map((ch, j) => {
            const i = winStart + j;
            const cls = i < typed.length ? (typed[i] === ch ? "ok" : "err") : i === typed.length ? "todo cur" : "todo";
            return (
              <span key={i} className={cls}>
                {ch}
              </span>
            );
          })}
        </div>
        <textarea
          ref={inputRef}
          className="typing-input"
          aria-label="Type the passage here"
          autoFocus
          autoCapitalize="off"
          autoCorrect="off"
          autoComplete="off"
          spellCheck={false}
          value={typed}
          disabled={phase === "done"}
          onChange={(e) => onChange(e.target.value)}
          onPaste={(e) => (e.preventDefault(), toast("Paste is disabled in the typing test."))}
          onDrop={(e) => e.preventDefault()}
        />
        <div className="row between">
          <span className="small muted">{phase === "ready" ? "Click the passage and start typing." : phase === "running" ? "Keep going — fix mistakes with Backspace." : "Finished."}</span>
          <div className="row">
            <button className="btn sm" onClick={() => reset(false)}>
              Restart
            </button>
            <button className="btn sm" onClick={() => reset(true)}>
              New passage
            </button>
            {phase === "running" && (
              <button className="btn sm primary" onClick={() => finish(elapsed)}>
                Finish now
              </button>
            )}
          </div>
        </div>
      </div>

      {phase === "done" && (
        <div className="grid cols-3">
          <div className="card stat">
            <span className="label">Net speed</span>
            <span className="value">
              {Math.round(result?.net_wpm ?? stats.net)}
              <small> WPM</small>
            </span>
            <span className="small faint">Gross {Math.round(result?.gross_wpm ?? stats.gross)} WPM</span>
          </div>
          <div className="card stat">
            <span className="label">Accuracy</span>
            <span className="value">
              {Math.round(result?.accuracy ?? stats.accuracy)}
              <small>%</small>
            </span>
            <span className="small faint">{stats.errors} uncorrected errors</span>
          </div>
          <div className="card small muted">
            Many assessments look for about 30–35 net WPM with 90%+ accuracy for general roles, and more for data-entry roles. Accuracy first — speed follows with practice.
          </div>
        </div>
      )}

      {history.data?.results.length ? (
        <div className="card">
          <h3>Recent results</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>When</th>
                  <th>Duration</th>
                  <th>Net WPM</th>
                  <th>Accuracy</th>
                </tr>
              </thead>
              <tbody>
                {history.data.results.slice(0, 10).map((r) => (
                  <tr key={r.id}>
                    <td>{fmtTime(r.created_at)}</td>
                    <td>{r.seconds}s</td>
                    <td>{Math.round(r.net_wpm)}</td>
                    <td>{Math.round(r.accuracy)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : null}
    </div>
  );
}
