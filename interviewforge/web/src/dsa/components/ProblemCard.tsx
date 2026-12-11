import { useCallback, useEffect, useRef, useState } from "react";
import { loadProblem, show, showArgs, type Problem, type ProblemMeta } from "../data";
import { getRunner, type RunnerStatus, type TestResult } from "../runner/pyRunner";
import { buildModel, type VizModel } from "../viz/model";
import Visualizer, { withArgs } from "../viz/Visualizer";
import Editor from "./Editor";

interface Props {
  meta: ProblemMeta;
  expanded: boolean;
  solved: boolean;
  savedCode?: string;
  onToggle: () => void;
  onSolved: () => void;
  onUnsolve: () => void;
  onSaveCode: (code: string) => void;
  /** submits on this problem that failed at least one test */
  failCount?: number;
  onFailed?: () => void;
  /** open the guide for this problem's pattern */
  onOpenPattern?: (topic: string, pattern: string) => void;
}

type Row = { index: number; hidden: boolean; pending?: boolean; result?: TestResult };

function useRunnerStatus(active: boolean) {
  const [s, setS] = useState<RunnerStatus>("loading");
  useEffect(() => {
    if (!active) return;
    const r = getRunner();
    const off = r.onStatus(setS);
    return () => {
      off();
    };
  }, [active]);
  return s;
}

export default function ProblemCard({ meta, expanded, solved, savedCode, onToggle, onSolved, onUnsolve, onSaveCode, failCount = 0, onFailed, onOpenPattern }: Props) {
  const [problem, setProblem] = useState<Problem | null>(null);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [code, setCode] = useState<string | null>(null);
  const [rows, setRows] = useState<Row[]>([]);
  const [mode, setMode] = useState<"run" | "submit" | null>(null);
  const [verdict, setVerdict] = useState<{ passed: number; total: number; submit: boolean } | null>(null);
  const [model, setModel] = useState<VizModel | null>(null);
  const [vizState, setVizState] = useState<"idle" | "running" | "error">("idle");
  const [vizMsg, setVizMsg] = useState<string | null>(null);
  const [stepLine, setStepLine] = useState<number | null>(null);
  const [showAnswer, setShowAnswer] = useState(false);
  const [showHint, setShowHint] = useState(false);
  const [showExplain, setShowExplain] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const status = useRunnerStatus(expanded);
  const vizSeq = useRef(0);
  const lastVizCode = useRef<string | null>(null);

  useEffect(() => {
    if (!expanded || problem) return;
    loadProblem(meta)
      .then((p) => {
        setProblem(p);
        setCode(savedCode ?? p.starter);
      })
      .catch((e) => setLoadErr(String(e.message ?? e)));
  }, [expanded, meta, problem, savedCode]);

  const payloadFor = useCallback(
    (p: Problem, src: string, t: Problem["tests"][number]) => ({ code: src, fn: p.fn, input: t.input, types: p.params.map((x) => x.type), ret: p.ret, expected: t.expected, compare: p.compare }),
    [],
  );

  const visualize = useCallback(
    async (src: string) => {
      if (!problem) return;
      const first = problem.tests.find((t) => !t.hidden) ?? problem.tests[0];
      const seq = ++vizSeq.current;
      lastVizCode.current = src;
      const runner = getRunner();
      runner.cancel("viz");
      setVizState("running");
      const trace = await runner.run("trace", { ...payloadFor(problem, src, first), maxSteps: 3000 }, { tag: "viz" });
      if (seq !== vizSeq.current || (trace as any).cancelled) return;
      if (trace.timedOut) {
        setVizState("error");
        setVizMsg(trace.error);
        setModel(null);
        return;
      }
      if (trace.error && !trace.steps.length) {
        setVizState("error");
        setVizMsg(trace.error);
        setModel(null);
        return;
      }
      setModel(withArgs(buildModel(trace, problem, src), trace.args));
      setVizMsg(trace.error);
      setVizState("idle");
    },
    [problem, payloadFor],
  );

  // Live visualizer: 600 ms after the user stops typing, trace the first visible test.
  useEffect(() => {
    if (!expanded || !problem || code === null) return;
    const t = setTimeout(() => {
      if (code !== lastVizCode.current && code.trim() !== problem.starter.trim()) visualize(code);
      onSaveCode(code);
    }, 600);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, expanded, problem]);

  const runTests = async (submit: boolean) => {
    if (!problem || code === null || mode) return;
    setMode(submit ? "submit" : "run");
    setNotice(null);
    const tests = problem.tests.map((t, index) => ({ t, index })).filter(({ t }) => submit || !t.hidden);
    setRows(tests.map(({ t, index }) => ({ index, hidden: t.hidden, pending: true })));
    if (!submit) visualize(code);
    const runner = getRunner();
    let passed = 0;
    for (let k = 0; k < tests.length; k++) {
      const { t, index } = tests[k];
      const r = await runner.run("test", payloadFor(problem, code, t));
      if (r.ok) passed++;
      setRows((rs) => rs.map((x) => (x.index === index ? { ...x, pending: false, result: r } : x)));
      if (r.compile) {
        // A syntax error or missing function fails every test the same way — stop here.
        setRows((rs) => rs.map((x) => (x.pending ? { ...x, pending: false, result: { ...r, ok: false } } : x)));
        break;
      }
    }
    setVerdict({ passed, total: tests.length, submit });
    if (submit && passed === tests.length) onSolved();
    else if (submit) onFailed?.();
    setMode(null);
  };

  const ioFor = (t: Problem["tests"][number]) => ({ input: problem ? showArgs(problem, t.input) : "", output: show(t.expected) });
  const visible = problem?.tests.filter((t) => !t.hidden) ?? [];

  return (
    <article className={`dsa-card${solved ? " solved" : ""}${expanded ? " open" : ""}`} id={`p-${meta.id}`}>
      <button type="button" className="dsa-card-head" onClick={onToggle} aria-expanded={expanded}>
        <span className="dsa-title">
          {meta.n}. {meta.title} <span className="dsa-muted">· {meta.topic}</span>
        </span>
        <span className="dsa-tags">
          {solved && <span className="dsa-solved-mark">✓ Solved</span>}
          <span className={`dsa-diff d-${meta.difficulty.toLowerCase()}`}>{meta.difficulty}</span>
        </span>
      </button>

      {expanded && (
        <div className="dsa-card-body">
          {loadErr && <div className="dsa-error">{loadErr}</div>}
          {!problem && !loadErr && <div className="dsa-muted small">Loading problem…</div>}
          {problem && code !== null && (
            <>
              <div className="dsa-statement" dangerouslySetInnerHTML={{ __html: mdLite(problem.statement) }} />
              {meta.companies.length > 0 && <div className="dsa-muted small">Asked in the style of: {meta.companies.slice(0, 6).join(", ")}</div>}
              {problem.constraints.length > 0 && (
                <ul className="dsa-constraints small">
                  {problem.constraints.map((c) => (
                    <li key={c}>
                      <code>{c}</code>
                    </li>
                  ))}
                </ul>
              )}
              <div className="dsa-tests">
                {visible.map((t, k) => {
                  const io = ioFor(t);
                  return (
                    <div key={k} className="dsa-testbox">
                      <span className="dsa-muted">Test {k + 1}</span> Input: {io.input}
                      <br />
                      <span className="dsa-muted">Output:</span> {io.output}
                    </div>
                  );
                })}
                <div className="dsa-muted small">+ {problem.tests.length - visible.length} hidden tests on Submit (edge cases and a large input).</div>
              </div>

              <div className="dsa-grid">
                <div className="dsa-left">
                  <Editor value={code} onChange={setCode} stepLine={stepLine} label={`Python solution for ${meta.title}`} />
                  <div className="dsa-row">
                    <button type="button" className="dsa-btn primary" onClick={() => runTests(false)} disabled={!!mode}>
                      {mode === "run" ? "Running…" : "Run & visualize"}
                    </button>
                    <button type="button" className="dsa-btn" onClick={() => runTests(true)} disabled={!!mode}>
                      {mode === "submit" ? "Submitting…" : "Submit"}
                    </button>
                    <button
                      type="button"
                      className="dsa-btn ghost"
                      onClick={() => setCode(problem.starter)}
                      title="Replace your code with the starter template (Ctrl+Z undoes it)"
                    >
                      Reset
                    </button>
                    <span className="dsa-muted small">{status === "loading" ? "Loading Python…" : status === "error" ? "Python failed to load" : "Python ready"}</span>
                  </div>
                  <div className="dsa-muted small">Tab inserts 4 spaces · press Esc then Tab to leave the editor · code is saved on this device.</div>
                </div>
                <div className="dsa-right" aria-live="polite">
                  {rows.length > 0 && (
                    <div className="dsa-results">
                      {verdict && (
                        <div className={`dsa-verdict ${verdict.passed === verdict.total ? "pass" : "fail"}`}>
                          {verdict.passed}/{verdict.total} tests passed{verdict.submit ? (verdict.passed === verdict.total ? " — solved!" : " — not solved yet") : ""}
                        </div>
                      )}
                      {!solved && ((verdict?.submit && verdict.passed < verdict.total) || failCount >= 2) && (
                        <div className="dsa-stuck">
                          <strong>Stuck?</strong> This is a <em>{problem.subtopic}</em> problem ({problem.topic}).
                          <div className="dsa-row">
                            {onOpenPattern && (
                              <button type="button" className="dsa-btn sm" onClick={() => onOpenPattern(problem.topic, problem.subtopic)}>
                                Learn the pattern
                              </button>
                            )}
                            <button type="button" className="dsa-btn sm ghost" onClick={() => setShowExplain((x) => !x)}>
                              {showExplain ? "Hide explanation" : "Explain the approach"}
                            </button>
                          </div>
                          {showExplain && (
                            <div className="dsa-answer">
                              <p dangerouslySetInnerHTML={{ __html: mdLite(problem.approach) }} />
                              <p className="small">
                                <strong>Complexity.</strong> Time {problem.complexity.time} · Space {problem.complexity.space}
                              </p>
                            </div>
                          )}
                        </div>
                      )}
                      {rows.map((row) => {
                        const r = row.result;
                        const t = problem.tests[row.index];
                        return (
                          <div key={row.index} className={`dsa-result ${row.pending ? "pending" : r?.ok ? "pass" : "fail"}`}>
                            <div className="dsa-result-head">
                              <strong>{row.pending ? "…" : r?.ok ? "PASS" : r?.timedOut ? "TIME" : "FAIL"}</strong> Test {row.index + 1}
                              {row.hidden ? " (hidden)" : ""}
                              {r && !r.timedOut && <span className="dsa-muted"> · {r.ms < 1 ? "<1" : Math.round(r.ms)} ms</span>}
                            </div>
                            {r && !row.hidden && !r.ok && !r.error && (
                              <div className="mono small">
                                Input: {showArgs(problem, t.input, 120)}
                                <br />
                                Got: {show(r.got, 160)}
                                <br />
                                Expected: {show(t.expected, 160)}
                              </div>
                            )}
                            {r?.error && <div className="mono small dsa-err">{r.error}</div>}
                            {r?.stdout && !row.hidden && <pre className="dsa-stdout">{r.stdout}</pre>}
                          </div>
                        );
                      })}
                    </div>
                  )}
                  <div className="dsa-vizbox">
                    {vizState === "running" && !model && <div className="dsa-muted small">Tracing your code on Test 1…</div>}
                    {vizState === "error" && <div className="dsa-err small mono">{vizMsg}</div>}
                    {!model && vizState === "idle" && <div className="dsa-muted small">Start typing — the visualizer runs your code on Test 1 as you go (600 ms after you pause), or press Run & visualize.</div>}
                    {model && (
                      <>
                        {vizMsg && <div className="dsa-err small mono">Stopped: {vizMsg}</div>}
                        <Visualizer model={model} problem={problem} onLine={setStepLine} />
                      </>
                    )}
                  </div>
                </div>
              </div>

              <div className="dsa-row">
                <button type="button" className="dsa-link" onClick={() => setShowHint((x) => !x)}>
                  {showHint ? "Hide hint" : "Show hint"}
                </button>
                <button type="button" className="dsa-link" onClick={() => setShowAnswer((x) => !x)}>
                  {showAnswer ? "Hide answer" : "Show answer"}
                </button>
              </div>
              {showHint && <div className="dsa-hint">{problem.hint}</div>}
              {showAnswer && (
                <div className="dsa-answer">
                  <p>
                    <strong>Approach.</strong> {problem.approach}
                  </p>
                  <p>
                    <strong>Complexity.</strong> Time {problem.complexity.time} · Space {problem.complexity.space}
                  </p>
                  <pre className="dsa-code">{problem.solution}</pre>
                  <button type="button" className="dsa-btn sm ghost" onClick={() => setCode(problem.solution)}>
                    Load into editor (to step through it)
                  </button>
                </div>
              )}
              <label className="dsa-check">
                <input
                  type="checkbox"
                  checked={solved}
                  onChange={(e) => {
                    if (!e.target.checked) onUnsolve();
                    else setNotice("Submit and pass every test (including hidden ones) to mark this solved.");
                  }}
                />
                Solved, all tests pass
              </label>
              {notice && <div className="dsa-muted small">{notice}</div>}
            </>
          )}
        </div>
      )}
    </article>
  );
}

/** Tiny, safe markdown: escapes HTML, then **bold** and `code`. */
function mdLite(s: string) {
  const esc = s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return esc.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`([^`]+)`/g, "<code>$1</code>");
}
