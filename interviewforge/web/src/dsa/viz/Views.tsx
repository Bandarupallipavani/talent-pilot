import type { HeapNode } from "../runner/pyRunner";
import { fmt, plain, pointersOf, tableOf, windowOf, type Val, type VizModel, type VizStep } from "./model";

const short = (v: Val, n = 6) => {
  const s = typeof v === "string" ? v : fmt(v, n + 2);
  return s.length > n ? s.slice(0, n - 1) + "…" : s;
};

// ------------------------------------------------------------------ Bars (arrays, sorting, pointers, windows)
export function Bars({ step, model, mode }: { step: VizStep; model: VizModel; mode: string }) {
  const arr = step.arr ?? [];
  const n = arr.length;
  if (!n) return <div className="viz-empty">The array is empty.</div>;
  const numeric = !model.primaryIsText && arr.every((x) => typeof x === "number");
  const W = 640;
  const gap = n > 60 ? 1 : 2;
  const bw = Math.max(2, Math.min(44, (W - gap * n) / n));
  const totalW = n * (bw + gap);
  const maxAbs = numeric ? Math.max(1, ...arr.map((x) => Math.abs(x as number))) : 1;
  const hasNeg = numeric && arr.some((x) => (x as number) < 0);
  const H = 150;
  const base = hasNeg ? H / 2 : H;
  const scale = (hasNeg ? H / 2 - 16 : H - 14) / maxAbs; // leave room for value labels
  const reads = new Set(step.reads);
  const writes = new Set(step.writes);
  const swapped = new Set(step.swaps.flat());
  const ptrs = pointersOf(step, n);
  const win = mode === "window" || mode === "pointers" ? windowOf(step, n) : null;
  const labels = n <= 40;
  const byIdx = new Map<number, string[]>();
  ptrs.forEach((p) => byIdx.set(p.at, [...(byIdx.get(p.at) ?? []), p.name]));
  const ptrRows = Math.max(0, ...[...byIdx.values()].map((v) => v.length));
  const top = win ? 18 : 4;
  const svgH = top + H + (labels ? 16 : 4) + ptrRows * 14 + (ptrRows ? 10 : 0);
  return (
    <svg className="viz-svg" viewBox={`0 0 ${Math.max(totalW, 200)} ${svgH}`} role="img" aria-label={`${model.primaryName ?? "array"}: ${fmt(arr, 200)}`}>
      {win && (
        <g className="viz-window">
          <path d={`M ${win[0] * (bw + gap)} ${top - 4} v -8 H ${(win[1] + 1) * (bw + gap) - gap} v 8`} fill="none" />
          <text x={((win[0] + win[1] + 1) * (bw + gap)) / 2} y={8} textAnchor="middle">
            window {win[1] - win[0] + 1}
          </text>
        </g>
      )}
      {arr.map((x, i) => {
        const cls = swapped.has(i) ? "swap" : writes.has(i) ? "write" : reads.has(i) ? "read" : win && i >= win[0] && i <= win[1] ? "inwin" : "";
        const xpos = i * (bw + gap);
        if (!numeric) {
          return (
            <g key={i} className={`viz-cell ${cls}`}>
              <rect x={xpos} y={top + H - 34} width={bw} height={30} rx={4} />
              {bw >= 10 && (
                <text x={xpos + bw / 2} y={top + H - 14} textAnchor="middle">
                  {short(x, Math.max(1, Math.floor(bw / 7)))}
                </text>
              )}
            </g>
          );
        }
        const v = x as number;
        const h = Math.max(2, Math.abs(v) * scale);
        const y = v >= 0 ? top + base - h : top + base;
        return (
          <g key={i} className={`viz-bar ${cls}`}>
            <rect x={xpos} y={y} width={bw} height={h} rx={Math.min(4, bw / 3)} />
            {bw >= 16 && (
              <text x={xpos + bw / 2} y={v >= 0 ? y - 3 : y + h + 11} textAnchor="middle" className="val">
                {short(v, Math.floor(bw / 6))}
              </text>
            )}
          </g>
        );
      })}
      {hasNeg && <line x1={0} x2={totalW} y1={top + base} y2={top + base} className="viz-axis" />}
      {labels &&
        arr.map((_, i) => (
          <text key={i} x={i * (bw + gap) + bw / 2} y={top + H + 12} textAnchor="middle" className="idx">
            {i}
          </text>
        ))}
      {[...byIdx.entries()].map(([at, names]) => {
        const x = Math.min(at, n - 1) * (bw + gap) + bw / 2 + (at === n ? bw / 2 + gap : 0);
        const y0 = top + H + (labels ? 16 : 4);
        return (
          <g key={at} className="viz-ptr">
            <path d={`M ${x} ${y0} l -4 6 h 8 z`} />
            {names.map((nm, k) => (
              <text key={nm} x={x} y={y0 + 16 + k * 13} textAnchor="middle">
                {nm}
              </text>
            ))}
          </g>
        );
      })}
    </svg>
  );
}

// ------------------------------------------------------------------ Table (DP tables, grids)
export function Table({ step, prev, names }: { step: VizStep; prev: VizStep | null; names?: string[] }) {
  const t = tableOf(step.locals, names);
  if (!t) return null;
  const old = prev ? tableOf(prev.locals, [t.name]) : null;
  const rows = t.rows.slice(0, 30);
  const cols = Math.min(30, Math.max(...rows.map((r) => r.length)));
  const ri = ["r", "row", "i", "nr"].map((k) => step.locals[k]).find((v) => typeof v === "number");
  const ci = ["c", "col", "j", "nc"].map((k) => step.locals[k]).find((v) => typeof v === "number");
  return (
    <div className="viz-table-wrap">
      <div className="viz-caption mono">{t.name}</div>
      <table className="viz-table" aria-label={`${t.name} table`}>
        <thead>
          <tr>
            {t.is2D && <th />}
            {Array.from({ length: cols }, (_, j) => (
              <th key={j}>{j}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {t.is2D && <th>{i}</th>}
              {row.slice(0, cols).map((cell, j) => {
                const was = old?.rows[i]?.[j];
                const changed = old && was !== undefined && JSON.stringify(was) !== JSON.stringify(cell);
                const here = t.is2D ? ri === i && ci === j : ri === j || ci === j;
                return (
                  <td key={j} className={changed ? "write" : here ? "here" : ""}>
                    {short(cell, 5)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// ------------------------------------------------------------------ Linked list
export function LinkedList({ step, model }: { step: VizStep; model: VizModel }) {
  const heap = step.heap;
  const listNodes = Object.entries(heap).filter(([, n]) => n.k === "l").map(([id]) => Number(id));
  const order = [...model.argOrder, ...listNodes.filter((id) => !model.argOrder.includes(id)).sort((a, b) => a - b)];
  if (!order.length) return <div className="viz-empty">Empty list (None).</div>;
  const pos = new Map(order.map((id, i) => [id, i]));
  const NW = 46, GAP = 30, top = 44;
  const ptrs = new Map<number, string[]>();
  for (const [k, v] of Object.entries(step.locals)) {
    const id = v && typeof v === "object" && "$n" in v ? (v as any).$n : null;
    if (id !== null && pos.has(id)) ptrs.set(id, [...(ptrs.get(id) ?? []), k]);
  }
  const W = order.length * (NW + GAP);
  return (
    <svg className="viz-svg" viewBox={`0 0 ${Math.max(W, 200)} 140`} role="img" aria-label="Linked list">
      <defs>
        <marker id="ll-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M0,0 L10,5 L0,10 z" className="viz-arrowhead" />
        </marker>
      </defs>
      {order.map((id) => {
        const n = heap[id] as HeapNode;
        const i = pos.get(id)!;
        const x = i * (NW + GAP);
        const next = n.next ?? null;
        let edge = null;
        if (next !== null && pos.has(next)) {
          const j = pos.get(next)!;
          const x2 = j * (NW + GAP);
          edge =
            j === i + 1 ? (
              <line x1={x + NW} y1={top + 16} x2={x2 - 1} y2={top + 16} className="viz-edge" markerEnd="url(#ll-arrow)" />
            ) : (
              <path d={`M ${x + NW / 2} ${top + 32} C ${x + NW / 2} ${top + 70}, ${x2 + NW / 2} ${top + 70}, ${x2 + NW / 2} ${top + 33}`} className="viz-edge back" fill="none" markerEnd="url(#ll-arrow)" />
            );
        }
        const names = ptrs.get(id) ?? [];
        return (
          <g key={id}>
            {edge}
            <rect x={x} y={top} width={NW} height={32} rx={6} className={`viz-node${names.length ? " here" : ""}`} />
            <text x={x + NW / 2} y={top + 21} textAnchor="middle" className="viz-node-val">
              {short(n.v, 5)}
            </text>
            {names.map((nm, k) => (
              <text key={nm} x={x + NW / 2} y={top - 8 - k * 12} textAnchor="middle" className="viz-ptr-label">
                {nm}
              </text>
            ))}
          </g>
        );
      })}
    </svg>
  );
}

// ------------------------------------------------------------------ Binary tree
export function Tree({ step, model }: { step: VizStep; model: VizModel }) {
  const heap = step.heap;
  const root = model.rootNodes.find((r) => heap[r]?.k === "t");
  if (root === undefined) return <div className="viz-empty">Empty tree (None).</div>;
  const pos = new Map<number, { x: number; d: number }>();
  let order = 0;
  const seen = new Set<number>();
  (function walk(id: number | null | undefined, d: number) {
    if (id === null || id === undefined || !heap[id] || seen.has(id) || seen.size > 120) return;
    seen.add(id);
    walk(heap[id].left, d + 1);
    pos.set(id, { x: order++, d });
    walk(heap[id].right, d + 1);
  })(root, 0);
  const here = new Set<number>();
  for (const v of Object.values(step.locals)) if (v && typeof v === "object" && "$n" in v) here.add((v as any).$n);
  const SX = 38, SY = 52, R = 15;
  const depth = Math.max(...[...pos.values()].map((p) => p.d));
  const W = order * SX + 20;
  const px = (id: number) => 10 + pos.get(id)!.x * SX + SX / 2;
  const py = (id: number) => 22 + pos.get(id)!.d * SY;
  return (
    <svg className="viz-svg" viewBox={`0 0 ${Math.max(W, 200)} ${(depth + 1) * SY + 10}`} role="img" aria-label="Binary tree">
      {[...pos.keys()].flatMap((id) =>
        [heap[id].left, heap[id].right]
          .filter((c): c is number => c !== null && c !== undefined && pos.has(c))
          .map((c) => <line key={`${id}-${c}`} x1={px(id)} y1={py(id)} x2={px(c)} y2={py(c)} className="viz-edge" />),
      )}
      {[...pos.keys()].map((id) => (
        <g key={id} className={`viz-tnode${here.has(id) ? " here" : ""}`}>
          <circle cx={px(id)} cy={py(id)} r={R} />
          <text x={px(id)} y={py(id) + 4} textAnchor="middle">
            {short(heap[id].v, 4)}
          </text>
        </g>
      ))}
    </svg>
  );
}

// ------------------------------------------------------------------ Graph (BFS / DFS / shortest paths / MST)
export function Graph({ step, n, edges, directed, reverse }: { step: VizStep; n: number; edges: number[][]; directed: boolean; reverse?: boolean }) {
  const N = Math.min(n, 40);
  const R = N <= 8 ? 90 : 120;
  const cx = R + 30, cy = R + 24;
  const p = (i: number) => [cx + R * Math.cos((2 * Math.PI * i) / N - Math.PI / 2), cy + R * Math.sin((2 * Math.PI * i) / N - Math.PI / 2)];
  const L = step.locals;
  const asList = (v: Val): Val[] => {
    const x = plain(v);
    return Array.isArray(x) ? x : x?.__set ?? [];
  };
  const pick = (names: string[]) => names.map((k) => L[k]).find((v) => v !== undefined);
  const visitedRaw = plain(pick(["visited", "seen", "visit", "done", "state"]));
  const visited = new Set<number>(
    Array.isArray(visitedRaw) && visitedRaw.every((x) => typeof x === "boolean" || typeof x === "number") && visitedRaw.length === n
      ? visitedRaw.map((x, i) => (x ? i : -1)).filter((i) => i >= 0)
      : asList(visitedRaw ?? []).filter((x) => typeof x === "number"),
  );
  const queue = asList(pick(["queue", "q", "dq", "heap", "frontier"]) ?? []).map((x) => (Array.isArray(x) ? x[x.length - 1] : x));
  const stack = asList(pick(["stack"]) ?? []);
  const dist = plain(pick(["dist", "distance", "distances"]));
  const cur = ["node", "u", "cur", "curr", "course", "vertex"].map((k) => L[k]).find((v) => typeof v === "number");
  const nb = ["nb", "nei", "neighbor", "neighbour", "nxt", "v"].map((k) => L[k]).find((v) => typeof v === "number");
  const order = plain(L.order ?? L.result ?? L.res);
  return (
    <div>
      <svg className="viz-svg" viewBox={`0 0 ${2 * cx} ${2 * cy - 10}`} role="img" aria-label="Graph">
        <defs>
          <marker id="g-arrow" viewBox="0 0 10 10" refX="22" refY="5" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M0,0 L10,5 L0,10 z" className="viz-arrowhead" />
          </marker>
        </defs>
        {edges.map((e, k) => {
          let [u, v] = e;
          if (reverse) [u, v] = [v, u];
          if (u >= N || v >= N) return null;
          const [x1, y1] = p(u), [x2, y2] = p(v);
          const hot = (u === cur && v === nb) || (!directed && v === cur && u === nb);
          return (
            <g key={k}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} className={`viz-edge${hot ? " hot" : ""}`} markerEnd={directed ? "url(#g-arrow)" : undefined} />
              {e.length > 2 && (
                <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 3} className="viz-weight" textAnchor="middle">
                  {e[2]}
                </text>
              )}
            </g>
          );
        })}
        {Array.from({ length: N }, (_, i) => {
          const [x, y] = p(i);
          const cls = i === cur ? "here" : i === nb ? "next" : queue.includes(i) || stack.includes(i) ? "frontier" : visited.has(i) ? "visited" : "";
          return (
            <g key={i} className={`viz-gnode ${cls}`}>
              <circle cx={x} cy={y} r={14} />
              <text x={x} y={y + 4} textAnchor="middle">
                {i}
              </text>
              {Array.isArray(dist) && dist[i] !== undefined && (
                <text x={x} y={y - 19} textAnchor="middle" className="viz-weight">
                  {String(dist[i]) === "inf" ? "∞" : short(dist[i], 4)}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      <div className="viz-legend small">
        {queue.length > 0 && <span>queue: [{queue.slice(0, 12).join(", ")}{queue.length > 12 ? ", …" : ""}]</span>}
        {stack.length > 0 && <span>stack: [{stack.slice(-12).join(", ")}]</span>}
        {visited.size > 0 && <span>visited: {visited.size}</span>}
        {Array.isArray(order) && order.length > 0 && <span>order: [{order.slice(0, 16).join(", ")}]</span>}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ Recursion call tree
export function CallTree({ step, model }: { step: VizStep; model: VizModel }) {
  const visible = model.calls.filter((c) => c.startStep <= step.i).slice(0, 120);
  if (!visible.length) return null;
  const kids = new Map<number | null, typeof visible>();
  visible.forEach((c) => kids.set(c.parent, [...(kids.get(c.parent) ?? []), c]));
  const pos = new Map<number, { x: number; y: number }>();
  let leaf = 0;
  (function lay(parent: number | null, depth: number): number[] {
    const xs: number[] = [];
    for (const c of kids.get(parent) ?? []) {
      const childXs = lay(c.id, depth + 1);
      const x = childXs.length ? (childXs[0] + childXs[childXs.length - 1]) / 2 : leaf++;
      pos.set(c.id, { x, y: depth });
      xs.push(x);
    }
    return xs;
  })(null, 0);
  const active = new Set(step.stack);
  const SX = 74, SY = 46;
  const maxY = Math.max(...[...pos.values()].map((p) => p.y));
  const W = Math.max(leaf, 1) * SX + 20;
  return (
    <div>
      <div className="viz-scroll">
      <svg className="viz-svg calltree" width={Math.max(W, 220)} height={(maxY + 1) * SY + 16} viewBox={`0 0 ${Math.max(W, 220)} ${(maxY + 1) * SY + 16}`} role="img" aria-label="Recursion call tree">
        {visible.map((c) =>
          c.parent && pos.has(c.parent) ? (
            <line key={`e${c.id}`} x1={10 + pos.get(c.parent)!.x * SX + SX / 2} y1={12 + pos.get(c.parent)!.y * SY + 22} x2={10 + pos.get(c.id)!.x * SX + SX / 2} y2={12 + pos.get(c.id)!.y * SY} className="viz-edge" />
          ) : null,
        )}
        {visible.map((c) => {
          const { x, y } = pos.get(c.id)!;
          const done = c.endStep <= step.i;
          const cls = c.id === step.cid ? "here" : active.has(c.id) ? "active" : done ? "done" : "";
          return (
            <g key={c.id} className={`viz-call ${cls}`}>
              <rect x={10 + x * SX + 3} y={12 + y * SY} width={SX - 6} height={22} rx={5} />
              <text x={10 + x * SX + SX / 2} y={12 + y * SY + 15} textAnchor="middle">
                {callLabel(c)}
              </text>
              {done && c.ret !== undefined && (
                <text x={10 + x * SX + SX / 2} y={12 + y * SY + 33} textAnchor="middle" className="viz-ret">
                  → {short(c.ret, 8)}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      </div>
      {model.calls.length > 120 && <div className="small muted">Showing the first 120 of {model.calls.length} calls.</div>}
    </div>
  );
}

// ------------------------------------------------------------------ Variables + call stack
export function Vars({ step, model }: { step: VizStep; model: VizModel }) {
  const entries = Object.entries(step.locals);
  const path = step.stack.map((id) => model.calls[id - 1]).filter(Boolean);
  return (
    <div className="viz-vars">
      {path.length > 0 && (
        <div className="viz-stack small mono" aria-label="Call stack">
          {path.slice(-4).map((c, i) => (
            <span key={c.id}>
              {i > 0 && " › "}
              {c.fn}({short(c.args, 18)})
            </span>
          ))}
          {path.length > 4 && <span className="muted"> (depth {path.length})</span>}
        </div>
      )}
      {entries.length ? (
        <table>
          <tbody>
            {entries.map(([k, v]) => (
              <tr key={k}>
                <th className="mono">{k}</th>
                <td className="mono">{fmt(v, 90, step.heap)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <div className="small muted">No local variables yet.</div>
      )}
    </div>
  );
}

/** "fib(4)" — long arguments (lists, memo dicts) collapse to "…" so labels stay readable. */
function callLabel(c: { fn: string; args: string; argv?: string[] }) {
  const argv = c.argv ?? [c.args];
  const label = `${c.fn}(${argv.map((a) => (a.length > 7 ? "…" : a)).join(", ")})`;
  return label.length > 12 ? label.slice(0, 11) + "…" : label;
}
