import { useEffect, useMemo, useState } from "react";
import type { Problem } from "../data";
import { plain, tableOf, type VizModel } from "./model";
import { Bars, CallTree, Graph, LinkedList, Table, Tree, Vars } from "./Views";

const SPEEDS = [1, 2, 4, 8, 16, 32];

/** Picks the right drawing for the problem and data, and drives step-by-step playback. */
export default function Visualizer({ model, problem, onLine }: { model: VizModel; problem: Problem; onLine: (line: number | null) => void }) {
  const [i, setI] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(2); // index into SPEEDS (steps per second)
  const n = model.steps.length;
  const step = model.steps[Math.min(i, n - 1)];
  const prev = i > 0 ? model.steps[i - 1] : null;

  useEffect(() => {
    setI(0);
    setPlaying(false);
  }, [model]);
  useEffect(() => {
    onLine(step ? step.line : null);
  }, [step, onLine]);
  useEffect(() => () => onLine(null), [onLine]);
  useEffect(() => {
    if (!playing) return;
    if (i >= n - 1) {
      setPlaying(false);
      return;
    }
    const t = setTimeout(() => setI((x) => Math.min(n - 1, x + 1)), 1000 / SPEEDS[speed]);
    return () => clearTimeout(t);
  }, [playing, i, n, speed]);

  const graphSpec = useMemo(() => {
    const args = (model as any).argsPlain as Record<string, any> | undefined;
    const p = problem.params;
    const nParam = p.find((x) => ["n", "num_courses", "numCourses", "num_nodes"].includes(x.name));
    const eParam = p.find((x) => ["edges", "prerequisites", "connections", "graph"].includes(x.name));
    if (!nParam || !eParam || !args) return null;
    const directed = (/\bdirected\b/i.test(problem.statement) && !/undirected/i.test(problem.statement)) || eParam.name === "prerequisites";
    return { n: Number(args[nParam.name]), edges: args[eParam.name] as number[][], directed, reverse: eParam.name === "prerequisites" };
  }, [model, problem]);

  if (!n) return <div className="viz-empty">{model.error ? "The code stopped before running a line." : "Nothing to show yet — your function has no executable lines."}</div>;

  const kind = problem.viz;
  const hasTable = !!tableOf(step.locals);
  const grid = problem.params.some((x) => /List\[List\[/.test(x.type) && ["grid", "board"].includes(x.name));
  let main: JSX.Element | null = null;
  if (kind === "linkedlist") main = <LinkedList step={step} model={model} />;
  else if (kind === "tree") main = <Tree step={step} model={model} />;
  else if (kind === "graph" && graphSpec) main = <Graph step={step} {...graphSpec} />;
  else if (kind === "recursion") main = <CallTree step={step} model={model} />;
  else if (kind === "dp" && hasTable) main = <Table step={step} prev={prev} />;
  else if (grid && hasTable) main = <Table step={step} prev={prev} names={["grid", "board"]} />;
  else if (step.arr) main = <Bars step={step} model={model} mode={kind} />;
  else if (hasTable) main = <Table step={step} prev={prev} />;

  return (
    <div className="viz">
      {model.truncated && <div className="viz-notice">Too many steps — showing the first {n.toLocaleString()}. Try a smaller input or check for an infinite loop.</div>}
      <div className="viz-stage">{main ?? <div className="viz-empty small">No array, list, tree or table to draw for this code — follow the variables below.</div>}</div>
      <p className="viz-explain" aria-live="polite">
        <span className="mono">line {step.line}</span> · {step.explain}
      </p>
      <div className="viz-controls">
        <button type="button" className="dsa-btn sm" onClick={() => setI(0)} disabled={i === 0} aria-label="First step">
          ⏮
        </button>
        <button type="button" className="dsa-btn sm" onClick={() => setI((x) => Math.max(0, x - 1))} disabled={i === 0} aria-label="Step back">
          ◀
        </button>
        <button type="button" className="dsa-btn sm primary" onClick={() => (i >= n - 1 ? (setI(0), setPlaying(true)) : setPlaying((p) => !p))} aria-label={playing ? "Pause" : "Play"}>
          {playing ? "❚❚ Pause" : "▶ Play"}
        </button>
        <button type="button" className="dsa-btn sm" onClick={() => setI((x) => Math.min(n - 1, x + 1))} disabled={i >= n - 1} aria-label="Step forward">
          ▶
        </button>
        <input
          type="range"
          className="viz-scrub"
          min={0}
          max={n - 1}
          value={i}
          onChange={(e) => {
            setPlaying(false);
            setI(Number(e.target.value));
          }}
          aria-label="Scrub through steps"
        />
        <span className="small mono muted">
          {i + 1}/{n}
        </span>
        <label className="small muted viz-speed">
          Speed
          <input type="range" min={0} max={SPEEDS.length - 1} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} aria-label="Playback speed" />
          {SPEEDS[speed]}×
        </label>
      </div>
      {kind !== "recursion" && model.calls.length > 1 && model.calls.length <= 120 && kind !== "tree" && (
        <details className="viz-more">
          <summary className="small">Call tree ({model.calls.length} calls)</summary>
          <CallTree step={step} model={model} />
        </details>
      )}
      <Vars step={step} model={model} />
    </div>
  );
}

/** Attach plain argument values (for the graph view) to a model. */
export function withArgs(model: VizModel, args: Record<string, unknown> | undefined): VizModel {
  const argsPlain = Object.fromEntries(Object.entries(args ?? {}).map(([k, v]) => [k, plain(v)]));
  return Object.assign(model, { argsPlain });
}
