/**
 * Runs the browser's Python runtime (Pyodide) in Node: the same harness.py, the same JSON protocol.
 * Checks every published reference solution passes its own tests *in Pyodide*, and that the
 * visualizer model built from a Pyodide trace detects swaps, pointers and recursion correctly.
 */
import { beforeAll, describe, expect, it } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { loadPyodide } from "pyodide";
import { buildModel, pointersOf, windowOf } from "../viz/model";
import type { TraceResult } from "./pyRunner";

const ROOT = join(__dirname, "../../..");
let py: any;
const call = (fn: string, payload: unknown) => JSON.parse(py.globals.get(fn)(JSON.stringify(payload)));

beforeAll(async () => {
  py = await loadPyodide({ indexURL: join(ROOT, "node_modules/pyodide") });
  py.runPython(readFileSync(join(__dirname, "harness.py"), "utf8"));
}, 60_000);

const dataDir = join(ROOT, "public/dsa-data");
const problems = readdirSync(dataDir)
  .filter((f) => f !== "index.json")
  .flatMap((f) => JSON.parse(readFileSync(join(dataDir, f), "utf8")).problems);

describe("Pyodide runtime", () => {
  it("knows its Python version", () => {
    expect(py.runPython("import sys; sys.version_info.major")).toBe(3);
  });

  it(`all ${problems.length} reference solutions pass their own tests in Pyodide`, () => {
    const failures: string[] = [];
    for (const p of problems) {
      for (const [i, t] of p.tests.entries()) {
        const r = call("run_test", { code: p.solution, fn: p.fn, input: t.input, types: p.params.map((x: any) => x.type), ret: p.ret, expected: t.expected, compare: p.compare });
        if (!r.ok) failures.push(`${p.id} test ${i + 1}: ${r.error ?? JSON.stringify(r.got)}`);
      }
    }
    expect(failures).toEqual([]);
  }, 120_000);

  it("starter code fails cleanly (returns None) rather than crashing", () => {
    const p = problems.find((x: any) => x.fn === "two_sum");
    const r = call("run_test", { code: p.starter, fn: p.fn, input: p.tests[0].input, types: ["List[int]", "int"], ret: p.ret, expected: p.tests[0].expected });
    expect(r.ok).toBe(false);
    expect(r.got).toBeNull();
    expect(r.error).toBeNull();
  });
});

describe("visualizer model from a Pyodide trace", () => {
  const trace = (code: string, fn: string, input: unknown[], types: string[]): TraceResult => call("trace_run", { code, fn, input, types, ret: "", maxSteps: 3000 });

  it("detects swaps and explains them", () => {
    const code = "def bubble(a):\n    for end in range(len(a) - 1, 0, -1):\n        for i in range(end):\n            if a[i] > a[i + 1]:\n                a[i], a[i + 1] = a[i + 1], a[i]\n    return a\n";
    const m = buildModel(trace(code, "bubble", [[3, 1, 2]], ["List[int]"]), { params: [{ name: "a", type: "List[int]" }] });
    expect(m.result).toEqual([1, 2, 3]);
    const swapSteps = m.steps.filter((s) => s.swaps.length);
    expect(swapSteps.length).toBe(2);
    expect(swapSteps[0].explain).toContain("swapped a[0] and a[1]");
    expect(swapSteps[0].arr).toEqual([1, 3, 2]);
    expect(m.steps[m.steps.length - 1].arr).toEqual([1, 2, 3]);
    // pointer i is drawn under the array
    expect(pointersOf(swapSteps[0], 3).map((p) => p.name)).toContain("i");
  });

  it("finds binary-search pointers and the sliding window", () => {
    const code = "def f(a, x):\n    lo, hi = 0, len(a) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if a[mid] < x:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return lo\n";
    const m = buildModel(trace(code, "f", [[1, 3, 5, 7, 9], 7], ["List[int]", "int"]), { params: [{ name: "a", type: "List[int]" }, { name: "x", type: "int" }] });
    const s = m.steps.find((x) => x.locals.mid === 2)!;
    expect(pointersOf(s, 5).map((p) => p.name).sort()).toEqual(["hi", "lo", "mid"]);
    expect(windowOf(s, 5)).toEqual([0, 4]);
    expect(s.reads.length).toBe(0); // the line assigning mid reads nothing from a
    const readStep = m.steps.find((x) => x.reads.includes(2))!;
    expect(readStep.explain).toContain("read a[2] = 5");
  });

  it("tracks string reads by argument id", () => {
    const code = "def pal(s):\n    i, j = 0, len(s) - 1\n    while i < j:\n        if s[i] != s[j]:\n            return False\n        i += 1\n        j -= 1\n    return True\n";
    const m = buildModel(trace(code, "pal", ["abcba"], ["str"]), { params: [{ name: "s", type: "str" }] });
    expect(m.primaryIsText).toBe(true);
    expect(m.steps.some((s) => s.reads.includes(0) && s.reads.includes(4))).toBe(true);
  });

  it("builds a call tree with return values for recursion", () => {
    const code = "def fib(n):\n    if n < 2:\n        return n\n    return fib(n - 1) + fib(n - 2)\n";
    const m = buildModel(trace(code, "fib", [5], ["int"]), { params: [{ name: "n", type: "int" }] });
    expect(m.calls.length).toBe(15);
    expect(m.calls[0].ret).toBe("5");
    expect(m.calls.every((c) => c.startStep <= c.endStep)).toBe(true);
    const deepest = Math.max(...m.steps.map((s) => s.stack.length));
    expect(deepest).toBe(5);
    expect(m.steps.some((s) => s.explain.includes("fib(1) returned 1"))).toBe(true);
  });

  it("reconstructs linked-list rewiring", () => {
    const code = "def rev(head):\n    prev = None\n    cur = head\n    while cur:\n        nxt = cur.next\n        cur.next = prev\n        prev = cur\n        cur = nxt\n    return prev\n";
    const m = buildModel(trace(code, "rev", [[1, 2, 3]], ["ListNode"]), { params: [{ name: "head", type: "ListNode" }] });
    expect(m.argOrder.length).toBe(3);
    const last = m.steps[m.steps.length - 1];
    const [a, b, c] = m.argOrder;
    expect(last.heap[a].next ?? null).toBeNull();
    expect(last.heap[b].next).toBe(a);
    expect(last.heap[c].next).toBe(b);
  });

  it("explains DP writes, node rewiring, set/deque changes, and falls back to the source line", () => {
    const dp = "def f(n):\n    dp = [[0] * 3 for _ in range(2)]\n    dp[1][2] = 7\n    return dp[1][2]\n";
    let m = buildModel(trace(dp, "f", [1], ["int"]), { params: [{ name: "n", type: "int" }] }, dp);
    expect(m.steps.map((s) => s.explain)).toContain("wrote dp[1][2] = 7");
    expect(m.steps.some((s) => s.explain.startsWith("created dp = [[0, 0, 0], [0, 0, 0]]"))).toBe(true);

    const rev = "def rev(head):\n    prev = None\n    cur = head\n    while cur:\n        nxt = cur.next\n        cur.next = prev\n        prev = cur\n        cur = nxt\n    return prev\n";
    m = buildModel(trace(rev, "rev", [[1, 2]], ["ListNode"]), { params: [{ name: "head", type: "ListNode" }] }, rev);
    const ex = m.steps.map((s) => s.explain);
    expect(ex).toContain("node(2).next → node(1)");
    expect(ex.some((e) => e.includes("cur → node(1)"))).toBe(true);
    expect(ex.some((e) => e.startsWith("checked while cur:"))).toBe(true);

    const bfs = "from collections import deque\ndef f(s):\n    seen = {s}\n    q = deque([s])\n    u = q.popleft()\n    seen.add(5)\n    q.append(5)\n    return u\n";
    m = buildModel(trace(bfs, "f", [1], ["int"]), { params: [{ name: "s", type: "int" }] }, bfs);
    const ex2 = m.steps.map((s) => s.explain);
    expect(ex2.some((e) => e.includes("removed 1 from the front of q"))).toBe(true);
    expect(ex2, JSON.stringify(ex2)).toContain("added 5 to seen");
    expect(ex2).toContain("appended 5 to q");
  });

  it("caps runaway loops at the step limit", () => {
    const t = call("trace_run", { code: "def f():\n    n = 0\n    while True:\n        n += 1\n", fn: "f", input: [], types: [], ret: "", maxSteps: 3000 });
    expect(t.truncated).toBe(true);
    expect(t.steps.length).toBe(3000);
  });
});
