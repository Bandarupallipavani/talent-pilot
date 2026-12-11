/// <reference lib="webworker" />
/**
 * Python runtime worker: Pyodide (CPython compiled to WebAssembly) + our harness.
 * The main thread enforces time limits by terminating this worker, so a runaway loop can never freeze the page.
 */
import harness from "./harness.py?raw";

declare const self: DedicatedWorkerGlobalScope;

type Req = { id: number; kind: "test" | "trace"; payload: unknown };
let py: any = null;

const ready = (async () => {
  const base = new URL(`${import.meta.env.BASE_URL}pyodide/`, self.location.origin).href;
  const mod = await import(/* @vite-ignore */ base + "pyodide.mjs");
  py = await mod.loadPyodide({ indexURL: base, stdout: () => {}, stderr: () => {} });
  py.runPython(harness);
})();

ready.then(
  () => self.postMessage({ type: "ready" }),
  (e) => self.postMessage({ type: "init-error", error: String(e?.message ?? e) }),
);

self.onmessage = async (e: MessageEvent<Req>) => {
  const { id, kind, payload } = e.data;
  try {
    await ready;
    const fn = py.globals.get(kind === "trace" ? "trace_run" : "run_test");
    const out: string = fn(JSON.stringify(payload));
    fn.destroy?.();
    self.postMessage({ id, ok: true, result: JSON.parse(out) });
  } catch (err: any) {
    // e.g. a JS RangeError when deep recursion overflows the WebAssembly stack
    self.postMessage({ id, ok: false, error: String(err?.message ?? err).split("\n").slice(-3).join("\n") });
  }
};
