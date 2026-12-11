/**
 * Per-user practice progress in localStorage: solved problems, saved code, practice days, active plan.
 * Every access is wrapped in try/catch — private windows or blocked storage just mean nothing persists.
 */
import { useCallback, useEffect, useState } from "react";

export interface Progress {
  v: 1;
  solved: Record<string, string>; // id -> ISO date solved
  code: Record<string, string>; // id -> last code
  days: string[]; // YYYY-MM-DD with at least one solve
  fails?: Record<string, number>; // id -> submits that failed at least one test
  plan?: { key: string; startedAt: string; dayTimers: Record<number, number> }; // dayTimers: day -> started epoch ms
}

const empty = (): Progress => ({ v: 1, solved: {}, code: {}, days: [] });
const keyFor = (userId: string) => `dsa:v1:${userId}`;
export const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in local time

function read(userId: string): Progress {
  try {
    const raw = localStorage.getItem(keyFor(userId));
    if (!raw) return empty();
    const p = JSON.parse(raw);
    return p && p.v === 1 ? { ...empty(), ...p } : empty();
  } catch {
    return empty();
  }
}
function write(userId: string, p: Progress) {
  try {
    localStorage.setItem(keyFor(userId), JSON.stringify(p));
  } catch {
    /* storage full or blocked: keep going in memory */
  }
}

export function streakOf(days: string[]): number {
  const set = new Set(days);
  const d = new Date();
  if (!set.has(today())) d.setDate(d.getDate() - 1); // yesterday still keeps the streak alive
  let n = 0;
  while (set.has(d.toLocaleDateString("en-CA"))) {
    n++;
    d.setDate(d.getDate() - 1);
  }
  return n;
}

export function useProgress(userId: string) {
  const [p, setP] = useState<Progress>(() => read(userId));
  useEffect(() => setP(read(userId)), [userId]);
  const update = useCallback(
    (fn: (p: Progress) => Progress) =>
      setP((prev) => {
        const next = fn(prev);
        write(userId, next);
        return next;
      }),
    [userId],
  );
  return {
    progress: p,
    markSolved: (id: string) => update((x) => ({ ...x, solved: { ...x.solved, [id]: new Date().toISOString() }, days: x.days.includes(today()) ? x.days : [...x.days, today()] })),
    unmarkSolved: (id: string) =>
      update((x) => {
        const solved = { ...x.solved };
        delete solved[id];
        return { ...x, solved };
      }),
    recordFail: (id: string) => update((x) => ({ ...x, fails: { ...(x.fails ?? {}), [id]: ((x.fails ?? {})[id] ?? 0) + 1 } })),
    saveCode: (id: string, code: string) => update((x) => ({ ...x, code: { ...x.code, [id]: code } })),
    setPlan: (plan: Progress["plan"]) => update((x) => ({ ...x, plan })),
    exportJSON: () => JSON.stringify({ app: "InterviewForge DSA Practice", exportedAt: new Date().toISOString(), ...p }, null, 2),
    importJSON: (text: string) => {
      const data = JSON.parse(text);
      if (!data || typeof data.solved !== "object" || typeof data.code !== "object") throw new Error("That file isn't a DSA progress export.");
      update((x) => ({
        v: 1,
        solved: { ...x.solved, ...data.solved },
        code: { ...x.code, ...data.code },
        days: [...new Set([...x.days, ...(Array.isArray(data.days) ? data.days : [])])].sort(),
        fails: { ...(x.fails ?? {}), ...(data.fails && typeof data.fails === "object" ? data.fails : {}) },
        plan: data.plan ?? x.plan,
      }));
    },
  };
}

export interface PatternStat {
  topic: string;
  pattern: string;
  total: number;
  solved: number;
  /** problems with at least one failed submit that still aren't solved */
  stuck: number;
  fails: number;
  weak: boolean;
}

/** Per-pattern progress from local practice: a pattern is weak when the student keeps failing its problems. */
export function patternStats(problems: { id: string; topic: string; subtopic?: string }[], p: Progress): PatternStat[] {
  const m = new Map<string, PatternStat>();
  for (const x of problems) {
    if (!x.subtopic) continue;
    const k = `${x.topic}|${x.subtopic}`;
    const s = m.get(k) ?? { topic: x.topic, pattern: x.subtopic, total: 0, solved: 0, stuck: 0, fails: 0, weak: false };
    const f = p.fails?.[x.id] ?? 0;
    s.total++;
    s.fails += f;
    if (p.solved[x.id]) s.solved++;
    else if (f > 0) s.stuck++;
    m.set(k, s);
  }
  for (const s of m.values()) s.weak = s.stuck >= 2 || (s.fails >= 3 && s.solved < s.stuck + 1);
  return [...m.values()];
}
