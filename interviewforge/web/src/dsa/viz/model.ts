/**
 * Turns a raw trace (per-line deltas from harness.py) into fully reconstructed steps the views can render:
 * locals of the current frame, the call stack, the primary array with its reads/writes/swaps, the
 * linked-list/tree heap, and a one-line explanation of what the step did.
 */
import type { CallInfo, HeapNode, TraceResult } from "../runner/pyRunner";
import type { Problem } from "../data";

export type Val = any;

export interface VizStep {
  i: number;
  line: number;
  cid: number | null;
  locals: Record<string, Val>;
  stack: number[];
  heap: Record<string, HeapNode>;
  arr: Val[] | null; // primary array after this step
  reads: number[];
  writes: number[];
  swaps: [number, number][];
  pushes: number;
  explain: string;
  ret?: Val;
}

export interface VizModel {
  steps: VizStep[];
  calls: (CallInfo & { startStep: number; endStep: number })[];
  primaryName: string | null;
  primaryId: number | null;
  primaryIsText: boolean;
  rootNodes: number[]; // heap ids of node-typed arguments (list heads / tree roots)
  argOrder: number[]; // initial linked-list order
  truncated: boolean;
  error: string | null;
  result: Val;
}

/** Serialized value → plain JS (lists stay lists, sets/dicts become tagged objects for display). */
export function plain(v: Val): Val {
  if (v === null || typeof v !== "object") return v;
  if ("$l" in v) return v.$l.map(plain);
  if ("$t" in v) return v.$t.map(plain);
  if ("$q" in v) return v.$q.map(plain);
  if ("$s" in v) return { __set: v.$s.map(plain) };
  if ("$d" in v) return { __dict: v.$d.map(([k, x]: Val[]) => [plain(k), plain(x)]) };
  if ("$n" in v) return { __node: v.$n };
  if ("$o" in v) return { __obj: v.$o };
  return v;
}

export function fmt(v: Val, max = 80, heap?: Record<string, HeapNode>): string {
  const p = plain(v);
  const s = (function go(x: Val): string {
    if (x === null || x === undefined) return "None";
    if (typeof x === "boolean") return x ? "True" : "False";
    if (typeof x === "string") return JSON.stringify(x);
    if (typeof x !== "object") return String(x);
    if (Array.isArray(x)) return `[${x.map(go).join(", ")}]`;
    if (x.__set) return x.__set.length ? `{${x.__set.map(go).join(", ")}}` : "set()";
    if (x.__dict) return `{${x.__dict.map(([k, y]: Val[]) => `${go(k)}: ${go(y)}`).join(", ")}}`;
    if (x.__node !== undefined) return heap?.[x.__node] ? `node(${go(plain(heap[x.__node].v))})` : `node#${x.__node}`;
    if (x.__obj) return `<${x.__obj}>`;
    return JSON.stringify(x);
  })(p);
  return s.length > max ? s.slice(0, max - 1) + "…" : s;
}

const isScalar = (x: Val) => x === null || ["number", "string", "boolean"].includes(typeof x);
export const listId = (v: Val): number | null => (v && typeof v === "object" && ("$l" in v || "$q" in v) && typeof v.id === "number" ? v.id : null);
export const nodeId = (v: Val): number | null => (v && typeof v === "object" && "$n" in v ? v.$n : null);

export function buildModel(trace: TraceResult, problem: Pick<Problem, "params">, code = ""): VizModel {
  const codeLines = code.split("\n");
  const args = trace.args ?? {};
  const argIds = trace.argIds ?? {};
  // Primary array: first list-of-scalars or string argument.
  let primaryName: string | null = null;
  let primaryId: number | null = null;
  let arr: Val[] | null = null;
  let primaryIsText = false;
  for (const p of problem.params) {
    const a = args[p.name];
    if (typeof a === "string" && argIds[p.name]) {
      primaryName = p.name;
      primaryId = argIds[p.name];
      arr = a.split("");
      primaryIsText = true;
      break;
    }
    if (a && typeof a === "object" && "$l" in (a as any) && (a as any).$l.every(isScalar)) {
      primaryName = p.name;
      primaryId = (a as any).id;
      arr = plain(a);
      break;
    }
  }

  const rootNodes = problem.params.map((p) => nodeId(args[p.name])).filter((x): x is number => x !== null);
  let heap: Record<string, HeapNode> = { ...(trace.argHeap ?? {}) };
  const argOrder: number[] = [];
  for (const r of rootNodes) {
    let cur: number | null | undefined = r;
    const seen = new Set<number>();
    while (cur && heap[cur] && heap[cur].k === "l" && !seen.has(cur)) {
      seen.add(cur);
      argOrder.push(cur);
      cur = heap[cur].next;
    }
  }

  const localsByCall = new Map<number | null, Record<string, Val>>();
  const stack: number[] = [];
  const calls = trace.calls.map((c) => ({ ...c, startStep: Infinity, endStep: Infinity }));
  const steps: VizStep[] = [];
  const nameOfList = (oid: number, locals: Record<string, Val>) => {
    for (const [k, v] of Object.entries(locals)) if (listId(v) === oid) return k;
    for (const [k, id] of Object.entries(argIds)) if (id === oid) return k;
    return "list";
  };

  trace.steps.forEach((s, i) => {
    const prevLocals = localsByCall.get(s.c) ?? {};
    const locals = { ...prevLocals };
    for (const [k, v] of Object.entries(s.v ?? {})) locals[k] = v;
    for (const k of s.x ?? []) delete locals[k];
    localsByCall.set(s.c, locals);
    const prevHeap = heap;
    if (s.h) heap = { ...heap, ...s.h };

    const reads: number[] = [];
    const writes: number[] = [];
    const swaps: [number, number][] = [];
    const phrases: string[] = [];
    const before = arr ? arr.slice() : null;
    let pushes = 0;
    const listOps: string[] = [];

    for (const e of s.ev) {
      const [kind, oid] = e;
      if (kind === "call") {
        stack.push(oid);
        const c = calls[oid - 1];
        if (c) {
          c.startStep = Math.min(c.startStep, i);
          phrases.push(`called ${c.fn}(${c.args})`);
        }
        continue;
      }
      if (kind === "ret") {
        const idx = stack.lastIndexOf(oid);
        if (idx >= 0) stack.splice(idx, 1);
        continue;
      }
      if (oid === primaryId && arr) {
        if (kind === "r") reads.push(e[2]);
        else if (kind === "w") {
          arr[e[2]] = plain(e[3]);
          writes.push(e[2]);
        } else if (kind === "push") {
          arr.push(plain(e[3]));
          writes.push(arr.length - 1);
          pushes++;
        } else if (kind === "pop") arr.splice(e[2], 1);
        else if (kind === "ins") {
          arr.splice(e[2], 0, plain(e[3]));
          writes.push(e[2]);
        }
      } else if (kind === "push" || kind === "pop" || kind === "w") {
        const nm = nameOfList(oid, locals);
        listOps.push(kind === "push" ? `pushed ${fmt(e[3], 20)} onto ${nm}` : kind === "pop" ? `popped ${fmt(e[3], 20)} from ${nm}` : `wrote ${nm}[${e[2]}] = ${fmt(e[3], 20)}`);
      }
    }
    // Re-sync the primary array from any local that references it (covers sort(), slicing, etc.)
    if (primaryId !== null && !primaryIsText) {
      for (const v of Object.values(locals)) if (listId(v) === primaryId) arr = plain(v);
    }

    // Swap detection: two writes on one line that exchanged values.
    if (before && arr && writes.length >= 2) {
      const w = [...new Set(writes)];
      for (let a = 0; a < w.length; a++)
        for (let b = a + 1; b < w.length; b++) {
          const x = w[a], y = w[b];
          if (x !== y && arr[x] === before[y] && arr[y] === before[x] && before[x] !== before[y]) swaps.push([x, y]);
        }
    }
    const an = primaryName ?? "a";
    if (swaps.length) phrases.push(swaps.map(([x, y]) => `swapped ${an}[${x}] and ${an}[${y}]`).join(", "));
    else if (writes.length && arr) phrases.push(writes.slice(0, 2).map((w) => `wrote ${an}[${w}] = ${fmt(arr![w], 16)}`).join(", ") + (writes.length > 2 ? "…" : ""));
    if (listOps.length) phrases.push(listOps.slice(0, 2).join(", "));
    if (!writes.length && reads.length && arr) phrases.push(`read ${[...new Set(reads)].slice(0, 3).map((r) => `${an}[${r}] = ${fmt(arr![r], 12)}`).join(", ")}`);
    // Scalar variable changes in this frame
    const params = s.c ? calls[s.c - 1]?.params ?? [] : [];
    const arriving = (k: string) => !(k in prevLocals) && params.includes(k); // a parameter arriving, not a change
    const changed = Object.entries(s.v ?? {}).filter(([k, v]) => isScalar(v) && k !== "_" && !arriving(k));
    if (changed.length && phrases.length < 2) phrases.push(`set ${changed.slice(0, 3).map(([k, v]) => `${k} = ${fmt(v, 16)}`).join(", ")}`);
    // Pointer (node reference) moves
    const moved = Object.entries(s.v ?? {}).filter(([, v]) => nodeId(v) !== null);
    if (moved.length && phrases.length < 2) phrases.push(moved.slice(0, 3).map(([k, v]) => `${k} → ${fmt(v, 16, heap)}`).join(", "));
    // Linked-list / tree rewiring
    if (s.h && phrases.length < 2) {
      const rewired: string[] = [];
      for (const [id, n] of Object.entries(s.h)) {
        const old = prevHeap[id];
        if (!old) continue;
        const nodeName = `node(${fmt(n.v, 8)})`;
        const ref = (x: number | null | undefined) => (x ? `node(${fmt(heap[x]?.v, 8)})` : "None");
        if (n.k === "l" && old.next !== n.next) rewired.push(`${nodeName}.next → ${ref(n.next)}`);
        if (n.k === "t" && (old.left !== n.left || old.right !== n.right)) rewired.push(`${nodeName}: left ${ref(n.left)}, right ${ref(n.right)}`);
        if (JSON.stringify(old.v) !== JSON.stringify(n.v)) rewired.push(`${nodeName.replace(fmt(n.v, 8), fmt(old.v, 8))}.val = ${fmt(n.v, 8)}`);
      }
      if (rewired.length) phrases.push(rewired.slice(0, 2).join(", "));
    }
    // Container changes (lists, DP tables, sets, dicts, deques) that aren't the primary array
    if (phrases.length < 2) {
      for (const [k, v] of Object.entries(s.v ?? {})) {
        if (isScalar(v) || nodeId(v) !== null || (primaryId !== null && listId(v) === primaryId)) continue;
        if (arriving(k)) continue;
        const d = describeChange(k, plain(prevLocals[k]), plain(v), k in prevLocals);
        if (d) phrases.push(d);
        if (phrases.length >= 2) break;
      }
    }
    if ("ret" in s) {
      const c = s.c ? calls[s.c - 1] : null;
      if (c) c.endStep = i;
      phrases.push(c ? `${c.fn}(${c.args}) returned ${fmt(s.ret, 30)}` : `returned ${fmt(s.ret, 30)}`);
    }

    steps.push({
      i,
      line: s.l,
      cid: s.c,
      locals,
      stack: stack.slice(),
      heap,
      arr: arr ? arr.slice() : null,
      reads,
      writes,
      swaps,
      pushes,
      explain: phrases.length ? phrases.join("; ") : lineText(codeLines[s.l - 1]),
      ret: s.ret,
    });
  });

  return { steps, calls, primaryName, primaryId, primaryIsText, rootNodes, argOrder, truncated: trace.truncated, error: trace.error, result: trace.result };
}

export const POINTER_NAMES = ["i", "j", "k", "l", "r", "left", "right", "lo", "hi", "low", "high", "mid", "start", "end", "slow", "fast", "read", "write", "pos", "idx", "p1", "p2"];
export const WINDOW_PAIRS: [string, string][] = [["left", "right"], ["l", "r"], ["start", "end"], ["lo", "hi"], ["low", "high"], ["i", "j"]];

export function pointersOf(step: VizStep, len: number): { name: string; at: number }[] {
  const out: { name: string; at: number }[] = [];
  for (const name of POINTER_NAMES) {
    const v = step.locals[name];
    if (typeof v === "number" && Number.isInteger(v) && v >= 0 && v <= len) out.push({ name, at: v });
  }
  return out;
}

export function windowOf(step: VizStep, len: number): [number, number] | null {
  for (const [a, b] of WINDOW_PAIRS) {
    const x = step.locals[a];
    const y = step.locals[b];
    if (typeof x === "number" && typeof y === "number" && x >= 0 && y < len && x <= y) return [x, y];
  }
  return null;
}

/** First local that looks like a DP/memo table (1-D or 2-D list of scalars). */
export function tableOf(locals: Record<string, Val>, names = ["dp", "memo", "table", "tails", "cache", "grid", "board", "ways"]): { name: string; rows: Val[][]; is2D: boolean } | null {
  for (const name of names) {
    const v = plain(locals[name]);
    if (!Array.isArray(v) || !v.length) continue;
    if (v.every(Array.isArray)) return { name, rows: v as Val[][], is2D: true };
    if (v.every(isScalar)) return { name, rows: [v], is2D: false };
  }
  return null;
}

function lineText(src: string | undefined): string {
  const t = (src ?? "").trim();
  if (!t) return "ran the line";
  const short = t.length > 48 ? t.slice(0, 47) + "…" : t;
  return /^(if|elif|while|for|else)\b/.test(t) ? `checked ${short}` : /^return\b/.test(t) ? `evaluating ${short}` : `ran ${short}`;
}

function describeChange(name: string, before: Val, after: Val, existed: boolean): string | null {
  const f = (x: Val) => fmt(x, 16);
  if (!existed) return `created ${name} = ${fmt(after, 40)}`;
  if (Array.isArray(before) && Array.isArray(after)) {
    if (after.length === before.length + 1 && after.slice(0, -1).every((x, i) => JSON.stringify(x) === JSON.stringify(before[i]))) return `appended ${f(after[after.length - 1])} to ${name}`;
    if (after.length === before.length - 1) {
      if (after.every((x, i) => JSON.stringify(x) === JSON.stringify(before[i + 1]))) return `removed ${f(before[0])} from the front of ${name}`;
      if (after.every((x, i) => JSON.stringify(x) === JSON.stringify(before[i]))) return `popped ${f(before[before.length - 1])} from ${name}`;
    }
    if (after.length === before.length) {
      const cells: string[] = [];
      after.forEach((row, i) => {
        if (Array.isArray(row) && Array.isArray(before[i])) {
          row.forEach((x, j) => {
            if (JSON.stringify(x) !== JSON.stringify(before[i][j])) cells.push(`${name}[${i}][${j}] = ${f(x)}`);
          });
        } else if (JSON.stringify(row) !== JSON.stringify(before[i])) cells.push(`${name}[${i}] = ${f(row)}`);
      });
      if (cells.length) return `wrote ${cells.slice(0, 2).join(", ")}${cells.length > 2 ? "…" : ""}`;
    }
    return `updated ${name}`;
  }
  if (after?.__set && before?.__set) {
    const b = new Set(before.__set.map((x: Val) => JSON.stringify(x)));
    const a = new Set(after.__set.map((x: Val) => JSON.stringify(x)));
    const added = after.__set.filter((x: Val) => !b.has(JSON.stringify(x)));
    const removed = before.__set.filter((x: Val) => !a.has(JSON.stringify(x)));
    if (added.length) return `added ${added.slice(0, 3).map(f).join(", ")} to ${name}`;
    if (removed.length) return `removed ${removed.slice(0, 3).map(f).join(", ")} from ${name}`;
  }
  if (after?.__dict && before?.__dict) {
    const old = new Map(before.__dict.map(([k, v]: Val[]) => [JSON.stringify(k), JSON.stringify(v)]));
    const ch = after.__dict.filter(([k, v]: Val[]) => old.get(JSON.stringify(k)) !== JSON.stringify(v));
    if (ch.length) return `set ${ch.slice(0, 2).map(([k, v]: Val[]) => `${name}[${f(k)}] = ${f(v)}`).join(", ")}`;
  }
  return `updated ${name}`;
}
