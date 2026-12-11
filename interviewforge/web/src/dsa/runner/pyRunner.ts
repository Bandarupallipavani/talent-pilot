/**
 * Main-thread client for the Python worker.
 * - one job at a time, FIFO;
 * - each job gets its own time limit (default 3 s), started only once Python is loaded;
 * - on timeout the worker is terminated (killing any infinite loop) and a fresh one is started for later jobs.
 */
export type RunnerStatus = "loading" | "ready" | "error";

export interface TestPayload {
  code: string;
  fn: string;
  input: unknown[];
  types: string[];
  ret: string;
  expected?: unknown;
  compare?: string;
}
export interface TestResult {
  ok: boolean;
  got: unknown;
  ms: number;
  error: string | null;
  stdout: string;
  compile?: boolean;
  fn?: string;
  timedOut?: boolean;
}
export interface TraceResult {
  steps: Step[];
  calls: CallInfo[];
  truncated: boolean;
  error: string | null;
  result: unknown;
  stdout: string;
  args?: Record<string, unknown>;
  argIds?: Record<string, number>;
  argHeap?: Record<string, HeapNode>;
  timedOut?: boolean;
}
export interface Step {
  l: number;
  c: number | null;
  ev: any[];
  v?: Record<string, unknown>;
  x?: string[];
  h?: Record<string, HeapNode>;
  ret?: unknown;
}
export interface CallInfo {
  id: number;
  parent: number | null;
  fn: string;
  args: string;
  argv?: string[];
  params?: string[];
  line: number;
  depth: number;
  ret?: string;
}
export interface HeapNode {
  k: "l" | "t";
  v: unknown;
  next?: number | null;
  left?: number | null;
  right?: number | null;
}

interface Job {
  id: number;
  kind: "test" | "trace";
  payload: unknown;
  timeoutMs: number;
  tag?: string;
  resolve: (v: any) => void;
}

export const TIME_LIMIT_MS = 3000;

class PyRunner {
  private worker!: Worker;
  private ready!: Promise<void>;
  private queue: Job[] = [];
  private busy: Job | null = null;
  private nextId = 1;
  private timer: ReturnType<typeof setTimeout> | null = null;
  status: RunnerStatus = "loading";
  initError: string | null = null;
  private listeners = new Set<(s: RunnerStatus) => void>();

  constructor() {
    this.spawn();
  }

  onStatus(fn: (s: RunnerStatus) => void) {
    this.listeners.add(fn);
    fn(this.status);
    return () => this.listeners.delete(fn);
  }
  private setStatus(s: RunnerStatus) {
    this.status = s;
    this.listeners.forEach((f) => f(s));
  }

  private spawn() {
    this.setStatus("loading");
    this.worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    this.ready = new Promise<void>((resolve, reject) => {
      this.worker.onmessage = (e) => {
        const m = e.data;
        if (m.type === "ready") {
          this.setStatus("ready");
          resolve();
        } else if (m.type === "init-error") {
          this.initError = m.error;
          this.setStatus("error");
          reject(new Error(m.error));
        } else this.finish(m.id, m.ok ? m.result : this.failure(m.error));
      };
      this.worker.onerror = (e) => {
        this.initError = e.message || "The Python worker failed to start.";
        this.setStatus("error");
        reject(new Error(this.initError));
      };
    });
    this.ready.catch(() => {});
  }

  private failure(error: string) {
    return { ok: false, got: null, ms: 0, error, stdout: "", steps: [], calls: [], truncated: false, result: null };
  }

  private finish(id: number, result: unknown) {
    if (!this.busy || this.busy.id !== id) return;
    if (this.timer) clearTimeout(this.timer);
    const job = this.busy;
    this.busy = null;
    job.resolve(result);
    this.pump();
  }

  run(kind: "test", payload: TestPayload, opts?: { timeoutMs?: number; tag?: string }): Promise<TestResult>;
  run(kind: "trace", payload: TestPayload & { maxSteps?: number }, opts?: { timeoutMs?: number; tag?: string }): Promise<TraceResult>;
  run(kind: "test" | "trace", payload: unknown, opts: { timeoutMs?: number; tag?: string } = {}) {
    return new Promise((resolve) => {
      this.queue.push({ id: this.nextId++, kind, payload, timeoutMs: opts.timeoutMs ?? TIME_LIMIT_MS, tag: opts.tag, resolve });
      this.pump();
    });
  }

  /** Drop queued (not yet started) jobs with this tag — e.g. stale live-visualizer runs. */
  cancel(tag: string) {
    const dropped = this.queue.filter((j) => j.tag === tag);
    this.queue = this.queue.filter((j) => j.tag !== tag);
    dropped.forEach((j) => j.resolve({ ...this.failure("cancelled"), cancelled: true }));
  }

  private async pump(): Promise<void> {
    if (this.busy || !this.queue.length) return;
    const job = this.queue.shift()!;
    this.busy = job;
    try {
      await this.ready;
    } catch {
      this.busy = null;
      job.resolve(this.failure(`Python failed to load: ${this.initError}`));
      return this.pump();
    }
    if (this.busy !== job) return;
    this.timer = setTimeout(() => {
      // Infinite loop or far too slow: kill the worker outright and start a clean one.
      this.worker.terminate();
      this.busy = null;
      job.resolve({ ...this.failure(`Time limit exceeded (${job.timeoutMs / 1000}s) — check for an infinite loop or a slower-than-needed algorithm.`), timedOut: true });
      this.spawn();
      this.pump();
    }, job.timeoutMs);
    this.worker.postMessage({ id: job.id, kind: job.kind, payload: job.payload });
  }
}

let instance: PyRunner | null = null;
/** Lazily started: Python is only downloaded when someone opens a problem. */
export const getRunner = () => (instance ??= new PyRunner());
