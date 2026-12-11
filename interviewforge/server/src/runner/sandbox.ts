import { spawn, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import { config } from "../config";

/**
 * Sandboxed code execution. Each run is a throwaway Docker container:
 * no network, read-only root fs, small tmpfs, dropped capabilities, no-new-privileges,
 * unprivileged uid, memory/CPU/PID caps and a hard wall-clock kill.
 * Code + tests are passed on stdin; results come back on stdout after a marker line.
 */

export type Lang = "javascript" | "python";
export interface TestCase {
  input: unknown[];
  expected: unknown;
  hidden?: boolean;
  compare?: "exact" | "unordered" | "float";
}
export interface TestResult {
  index: number;
  passed: boolean;
  hidden: boolean;
  input?: unknown[];
  expected?: unknown;
  actual?: unknown;
  error?: string;
  ms: number;
}
export interface RunResult {
  ok: boolean;
  compileError?: string;
  timedOut?: boolean;
  results: TestResult[];
  passed: number;
  total: number;
  stdout: string;
  infraError?: string;
}

const MARKER = "__IF_RESULTS__";

const PY_HARNESS = `
import json, sys, time, copy, math
sys.setrecursionlimit(20000)
p = json.loads(sys.stdin.read())
ns = {}
def same(a, b, mode):
    if mode == "float":
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-6)
    if mode == "unordered" and isinstance(a, list) and isinstance(b, list):
        key = lambda x: json.dumps(x, sort_keys=True)
        return sorted(map(key, a)) == sorted(map(key, b))
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
try:
    exec(compile(p["code"], "solution.py", "exec"), ns)
except Exception as e:
    print("${MARKER}" + json.dumps({"compile_error": type(e).__name__ + ": " + str(e)})); sys.exit(0)
fn = ns.get(p["fn"])
if fn is None:
    print("${MARKER}" + json.dumps({"compile_error": "Function '" + p["fn"] + "' is not defined"})); sys.exit(0)
out = []
for i, t in enumerate(p["tests"]):
    s = time.perf_counter()
    try:
        r = fn(*copy.deepcopy(t["input"]))
        if isinstance(r, tuple): r = list(r)
        out.append({"i": i, "ok": same(r, t["expected"], t.get("compare", "exact")), "actual": r, "ms": (time.perf_counter()-s)*1000})
    except Exception as e:
        out.append({"i": i, "ok": False, "error": type(e).__name__ + ": " + str(e)[:300], "ms": (time.perf_counter()-s)*1000})
print("${MARKER}" + json.dumps({"results": out}, default=str))
`;

const JS_HARNESS = `
let buf='';process.stdin.on('data',d=>buf+=d);process.stdin.on('end',()=>{
const p=JSON.parse(buf);
const stable=v=>JSON.stringify(v,(k,x)=>x&&typeof x==='object'&&!Array.isArray(x)?Object.keys(x).sort().reduce((o,k)=>(o[k]=x[k],o),{}):x);
const same=(a,b,m)=>{ if(m==='float'&&typeof a==='number'&&typeof b==='number')return Math.abs(a-b)<=1e-6*Math.max(1,Math.abs(b));
 if(m==='unordered'&&Array.isArray(a)&&Array.isArray(b))return JSON.stringify(a.map(stable).sort())===JSON.stringify(b.map(stable).sort());
 return stable(a)===stable(b);};
let fn;
try{ fn=new Function(p.code+"\\n;return typeof "+p.fn+"!=='undefined'?"+p.fn+":undefined;")(); }
catch(e){ console.log("${MARKER}"+JSON.stringify({compile_error:e.name+': '+e.message})); return; }
if(typeof fn!=='function'){ console.log("${MARKER}"+JSON.stringify({compile_error:"Function '"+p.fn+"' is not defined"})); return; }
const out=[];
p.tests.forEach((t,i)=>{ const s=performance.now();
 try{ const r=fn(...structuredClone(t.input)); out.push({i,ok:same(r===undefined?null:r,t.expected,t.compare||'exact'),actual:r===undefined?null:r,ms:performance.now()-s}); }
 catch(e){ out.push({i,ok:false,error:String(e&&e.name)+': '+String(e&&e.message).slice(0,300),ms:performance.now()-s}); }});
console.log("${MARKER}"+JSON.stringify({results:out}));
});`;

let running = 0;
const waiters: (() => void)[] = [];
async function acquire() {
  if (running < config.runner.maxConcurrency) {
    running++;
    return;
  }
  await new Promise<void>((r) => waiters.push(r));
  running++;
}
function release() {
  running--;
  waiters.shift()?.();
}

export function runnerAvailable(): boolean {
  if (config.runner.mode !== "docker") return false;
  try {
    return spawnSync("docker", ["info", "--format", "{{.ServerVersion}}"], { timeout: 5000 }).status === 0;
  } catch {
    return false;
  }
}

export async function runCode(opts: { language: Lang; code: string; functionName: string; tests: TestCase[] }): Promise<RunResult> {
  const empty: RunResult = { ok: false, results: [], passed: 0, total: opts.tests.length, stdout: "" };
  if (config.runner.mode !== "docker") return { ...empty, infraError: "Code runner is disabled on this server." };
  if (opts.code.length > 50_000) return { ...empty, compileError: "Code too long (max 50k characters)." };
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(opts.functionName)) return { ...empty, infraError: "Invalid function name" };

  await acquire();
  const name = `if-run-${crypto.randomBytes(6).toString("hex")}`;
  const image = opts.language === "python" ? config.runner.pythonImage : config.runner.nodeImage;
  const cmd = opts.language === "python" ? ["python3", "-I", "-c", PY_HARNESS] : ["node", "--max-old-space-size=160", "-e", JS_HARNESS];
  const args = [
    "run", "--rm", "-i", "--name", name,
    "--network", "none",
    "--memory", "256m", "--memory-swap", "256m",
    "--cpus", "1", "--pids-limit", "64",
    "--read-only", "--tmpfs", "/tmp:rw,size=16m,noexec",
    "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
    "--user", "65534:65534",
    "--ulimit", "nofile=64:64", "--ulimit", "fsize=1048576",
    "--env", "HOME=/tmp",
    ...(config.runner.dockerRuntime ? ["--runtime", config.runner.dockerRuntime] : []),
    image, ...cmd,
  ];

  try {
    return await new Promise<RunResult>((resolve) => {
      const child = spawn("docker", args, { stdio: ["pipe", "pipe", "pipe"] });
      let stdout = "";
      let stderr = "";
      let timedOut = false;
      const LIMIT = 1_000_000;
      child.stdout.on("data", (d) => {
        if (stdout.length < LIMIT) stdout += d;
      });
      child.stderr.on("data", (d) => {
        if (stderr.length < 20_000) stderr += d;
      });
      const timer = setTimeout(() => {
        timedOut = true;
        spawn("docker", ["kill", name]).on("error", () => {});
        child.kill("SIGKILL");
      }, config.runner.timeoutMs);

      child.on("error", (e) => {
        clearTimeout(timer);
        resolve({ ...empty, infraError: `Runner unavailable: ${e.message}` });
      });
      child.on("close", () => {
        clearTimeout(timer);
        const idx = stdout.lastIndexOf(MARKER);
        const userOut = (idx >= 0 ? stdout.slice(0, idx) : stdout).slice(-4000);
        if (timedOut) return resolve({ ...empty, timedOut: true, stdout: userOut, compileError: `Time limit exceeded (${config.runner.timeoutMs / 1000}s). Check for infinite loops or a slower-than-needed algorithm.` });
        if (idx < 0) {
          const oom = /Killed|out of memory|heap/i.test(stderr);
          return resolve({ ...empty, stdout: userOut, compileError: oom ? "Memory limit exceeded (256 MB)." : (stderr.trim().split("\n").slice(-6).join("\n") || "Program crashed without output.") });
        }
        let parsed: any;
        try {
          parsed = JSON.parse(stdout.slice(idx + MARKER.length).split("\n")[0]);
        } catch {
          return resolve({ ...empty, stdout: userOut, compileError: "Could not read program output." });
        }
        if (parsed.compile_error) return resolve({ ...empty, stdout: userOut, compileError: parsed.compile_error });
        const results: TestResult[] = parsed.results.map((r: any) => {
          const t = opts.tests[r.i];
          const hidden = Boolean(t.hidden);
          return {
            index: r.i,
            passed: Boolean(r.ok),
            hidden,
            ms: Math.round(r.ms * 100) / 100,
            ...(hidden ? {} : { input: t.input, expected: t.expected, actual: r.actual }),
            ...(r.error ? { error: r.error } : {}),
          };
        });
        const passed = results.filter((r) => r.passed).length;
        resolve({ ok: passed === results.length, results, passed, total: results.length, stdout: userOut });
      });
      child.stdin.end(JSON.stringify({ code: opts.code, fn: opts.functionName, tests: opts.tests }));
    });
  } finally {
    release();
  }
}
