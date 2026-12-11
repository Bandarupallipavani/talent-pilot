import type { Item } from "../format";

/**
 * Shared helpers for the deterministic aptitude generators: a seeded PRNG, number formatting, exact
 * fraction helpers, option builders and `buildItems`, which turns per-subtopic template plans into
 * validated, de-duplicated `Item`s with sequential ids. Nothing here touches Math.random().
 */

// ---------------------------------------------------------------- PRNG

export function hashString(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class Rng {
  private f: () => number;
  constructor(seed: number | string) {
    this.f = mulberry32(typeof seed === "string" ? hashString(seed) : seed);
  }
  next(): number {
    return this.f();
  }
  /** integer in [lo, hi] inclusive */
  int(lo: number, hi: number): number {
    return lo + Math.floor(this.f() * (hi - lo + 1));
  }
  /** a multiple of `step` in [lo, hi] */
  step(lo: number, hi: number, step: number): number {
    return step * this.int(Math.ceil(lo / step), Math.floor(hi / step));
  }
  pick<T>(arr: readonly T[]): T {
    return arr[Math.floor(this.f() * arr.length)];
  }
  shuffle<T>(arr: readonly T[]): T[] {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(this.f() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }
  pickN<T>(arr: readonly T[], n: number): T[] {
    return this.shuffle(arr).slice(0, n);
  }
  chance(p: number): boolean {
    return this.f() < p;
  }
}

// ---------------------------------------------------------------- math

export const gcd = (a: number, b: number): number => {
  a = Math.abs(a);
  b = Math.abs(b);
  while (b) [a, b] = [b, a % b];
  return a;
};
export const lcm = (a: number, b: number): number => (a / gcd(a, b)) * b;
export const gcdAll = (xs: number[]) => xs.reduce((a, b) => gcd(a, b));
export const lcmAll = (xs: number[]) => xs.reduce((a, b) => lcm(a, b));
export const fact = (n: number): number => (n <= 1 ? 1 : n * fact(n - 1));
export const nCr = (n: number, r: number): number => {
  if (r < 0 || r > n) return 0;
  let v = 1;
  for (let i = 1; i <= r; i++) v = (v * (n - r + i)) / i;
  return Math.round(v);
};
export const nPr = (n: number, r: number): number => {
  if (r < 0 || r > n) return 0;
  let v = 1;
  for (let i = 0; i < r; i++) v *= n - i;
  return v;
};
export const modPow = (b: number, e: number, m: number): number => {
  let r = 1 % m;
  b %= m;
  while (e > 0) {
    if (e & 1) r = (r * b) % m;
    b = (b * b) % m;
    e = Math.floor(e / 2);
  }
  return r;
};
export const isPrime = (n: number) => {
  if (n < 2) return false;
  for (let i = 2; i * i <= n; i++) if (n % i === 0) return false;
  return true;
};
export const isInt = (x: number) => Number.isFinite(x) && Math.abs(x - Math.round(x)) < 1e-9;
export const round2 = (x: number) => Math.round(x * 100) / 100;

// ---------------------------------------------------------------- formatting

/** Indian digit grouping: 1250 -> 1,250; 125000 -> 1,25,000 */
export function group(n: number): string {
  const neg = n < 0;
  const s = String(Math.abs(Math.round(n)));
  if (s.length <= 3) return (neg ? "-" : "") + s;
  const last = s.slice(-3);
  let rest = s.slice(0, -3);
  const parts: string[] = [];
  while (rest.length > 2) {
    parts.unshift(rest.slice(-2));
    rest = rest.slice(0, -2);
  }
  if (rest) parts.unshift(rest);
  return (neg ? "-" : "") + parts.join(",") + "," + last;
}

/** integer -> grouped; otherwise up to 2 decimals with trailing zeros trimmed */
export function num(x: number): string {
  if (isInt(x)) return group(Math.round(x));
  const r = round2(x);
  const [i, d] = r.toFixed(2).split(".");
  const dd = d.replace(/0+$/, "");
  return group(Number(i)) + (dd ? "." + dd : "");
}
export const inr = (x: number) => "₹" + num(x);
export const pct = (x: number) => num(x) + "%";

export function reduce(n: number, d: number): [number, number] {
  if (d < 0) [n, d] = [-n, -d];
  const g = gcd(n, d) || 1;
  return [n / g, d / g];
}
/** proper/improper fraction "a/b" (or "a" when whole) */
export function frac(n: number, d: number): string {
  const [a, b] = reduce(n, d);
  return b === 1 ? String(a) : `${a}/${b}`;
}
/** mixed number: 50/3 -> "16 2/3" */
export function mixed(n: number, d: number): string {
  const [a, b] = reduce(n, d);
  if (b === 1) return group(a);
  const w = Math.floor(a / b);
  const rem = a - w * b;
  return w ? `${group(w)} ${rem}/${b}` : `${rem}/${b}`;
}
export const mixedPct = (n: number, d: number) => mixed(n, d) + "%";

/** same normalisation the validator uses */
export const norm = (s: string) => s.toLowerCase().replace(/\s+/g, " ").replace(/[^\p{L}\p{N} ]/gu, "").trim();
/** same tokenisation as the validator: words longer than one character, and every number */
const tokens = (s: string) => norm(s).split(" ").filter((w) => w.length > 1 || /\d/.test(w));
const words = (s: string) => new Set(tokens(s));
const pairs = (s: string) => {
  const t = tokens(s);
  return new Set(t.slice(1).map((w, i) => `${t[i]} ${w}`));
};
const jaccard = (a: Set<string>, b: Set<string>) => {
  let inter = 0;
  for (const w of a) if (b.has(w)) inter++;
  return inter / (a.size + b.size - inter || 1);
};

// ---------------------------------------------------------------- options

export interface Opts {
  answer: string;
  wrong: string[];
}

/** Text options: answer + candidate distractors (first three distinct ones win). */
export function textOpts(answer: string, cands: string[]): Opts {
  const seen = new Set([norm(answer)]);
  const wrong: string[] = [];
  for (const c of cands) {
    const k = norm(c);
    if (!k || seen.has(k)) continue;
    seen.add(k);
    wrong.push(c);
  }
  return { answer, wrong: wrong.slice(0, 3) };
}

/**
 * Numeric options. `cands` are the classic-mistake values, tried in order; if fewer than three distinct
 * survive, near misses answer ± k·step fill the rest.
 */
export function numOpts(ans: number, cands: number[], f: (x: number) => string = num, opt: { step?: number; min?: number } = {}): Opts {
  const min = opt.min ?? 1e-9;
  const answer = f(ans);
  const seen = new Set([norm(answer)]);
  const wrong: string[] = [];
  const add = (x: number) => {
    if (wrong.length >= 3 || !Number.isFinite(x) || x < min) return;
    const s = f(x);
    const k = norm(s);
    if (seen.has(k)) return;
    seen.add(k);
    wrong.push(s);
  };
  for (const c of cands) add(c);
  const step = opt.step ?? niceStep(ans);
  for (let k = 1; wrong.length < 3 && k < 40; k++) {
    add(ans + k * step);
    add(ans - k * step);
  }
  return { answer, wrong };
}

export function niceStep(x: number): number {
  const a = Math.abs(x);
  if (!isInt(a)) return a < 10 ? 0.5 : Math.max(1, Math.round(a / 10));
  if (a < 20) return 1;
  if (a < 100) return 2;
  const p = Math.pow(10, Math.floor(Math.log10(a)) - 1);
  return p;
}

/** Fraction options from [num, den] pairs. */
export function fracOpts(ans: [number, number], cands: [number, number][]): Opts {
  const answer = frac(ans[0], ans[1]);
  const seen = new Set([norm(answer)]);
  const wrong: string[] = [];
  const add = ([n, d]: [number, number]) => {
    if (wrong.length >= 3 || d <= 0 || n < 0 || n > d) return;
    const s = frac(n, d);
    const k = norm(s);
    if (seen.has(k)) return;
    seen.add(k);
    wrong.push(s);
  };
  cands.forEach(add);
  const [a, b] = reduce(ans[0], ans[1]);
  for (let k = 1; wrong.length < 3 && k < 20; k++) {
    add([a + k, b]);
    add([a, b + k]);
    add([a - k, b]);
  }
  return { answer, wrong };
}

// ---------------------------------------------------------------- items

export type Difficulty = 1 | 2 | 3 | 4;

export interface Draft extends Opts {
  prompt: string;
  concept: string;
  why: string;
  difficulty: Difficulty;
  important?: boolean;
  mistakes?: string[];
  tip?: string;
}
export type Template = (r: Rng) => Draft | null;
export interface Spec {
  t: Template;
  n: number;
}
export interface Plan {
  subtopic: string;
  specs: Spec[];
}

export interface BuildStats {
  subtopic: string;
  template: number;
  wanted: number;
  made: number;
}
export const lastStats: Record<string, BuildStats[]> = {};

const companiesFor = (d: Difficulty): Item["companies"] => (d <= 2 ? ["service"] : d === 3 ? ["service", "product"] : ["product", "top-tier"]);

/**
 * Run every template of every subtopic with its own seeded Rng and keep the drafts that are valid:
 * four distinct options (under the validator's normalisation), a prompt not seen before, and a
 * word set not ≥ 0.8 similar to an earlier item (the validator rejects ≥ 0.85).
 */
export function buildItems(slug: string, plan: Plan[]): Item[] {
  const out: Item[] = [];
  const sigs: { w: Set<string>; p: Set<string> }[] = [];
  let longest = 0;
  const prompts = new Set<string>();
  const stats: BuildStats[] = [];
  for (const { subtopic, specs } of plan) {
    specs.forEach(({ t, n }, ti) => {
      const r = new Rng(`${slug}|${subtopic}|${ti}`);
      let made = 0;
      for (let attempt = 0; made < n && attempt < n * 60; attempt++) {
        const d = t(r);
        if (!d) continue;
        const options = [d.answer, ...d.wrong.slice(0, 3)];
        if (options.length !== 4 || new Set(options.map(norm)).size !== 4 || options.some((o) => !norm(o))) continue;
        const pn = norm(d.prompt);
        if (prompts.has(pn)) continue;
        const text = d.prompt + " " + d.answer;
        const w = words(text);
        const p = pairs(text);
        // the validator rejects word-Jaccard >= 0.85 together with pair-Jaccard >= 0.6; keep a margin
        if (sigs.some((s) => jaccard(s.w, w) >= 0.8 && jaccard(s.p, p) >= 0.5)) continue;
        // keep "the correct option is clearly the longest" well under the validator's 25% limit
        const len = options.map((o) => o.length);
        const isLongest = len[0] > 1.15 * Math.max(...len.slice(1)) && len[0] - Math.max(...len.slice(1)) > 8;
        if (isLongest && longest + 1 > 0.15 * (out.length + 1)) continue;
        if (isLongest) longest++;
        prompts.add(pn);
        sigs.push({ w, p });
        made++;
        const item: Item = {
          id: "",
          subtopic,
          difficulty: d.difficulty,
          important: !!d.important,
          prompt: d.prompt,
          options,
          concept: d.concept,
          why: d.why,
          companies: companiesFor(d.difficulty),
        };
        if (d.mistakes?.length) item.mistakes = d.mistakes.slice(0, 3);
        if (d.tip) item.tip = d.tip;
        out.push(item);
      }
      stats.push({ subtopic, template: ti, wanted: n, made });
    });
  }
  lastStats[slug] = stats;
  out.forEach((it, i) => (it.id = `${slug}-${String(i + 1).padStart(4, "0")}`));
  return out;
}

// ---------------------------------------------------------------- shared vocab

export const MALE = ["Ravi", "Arjun", "Karan", "Vikram", "Rahul", "Suresh", "Mohan", "Aman", "Nikhil", "Rohit", "Sameer", "Varun", "Deepak", "Ajay", "Manoj", "Harish", "Gopal", "Tarun", "Vivek", "Anil", "Sanjay", "Imran", "Joseph", "Farhan"];
export const FEMALE = ["Priya", "Neha", "Anjali", "Kavya", "Meera", "Sneha", "Pooja", "Divya", "Ritu", "Asha", "Lata", "Nisha", "Shreya", "Isha", "Tanvi", "Swati", "Rekha", "Geeta", "Pallavi", "Sunita", "Fatima", "Mary", "Zoya", "Bhavna"];
export const PEOPLE = [...MALE, ...FEMALE];

// ---------------------------------------------------------------- exact fractions

/** A rational number [numerator, denominator], always reduced with a positive denominator. */
export type Q = [number, number];
export const q = (n: number, d = 1): Q => reduce(n, d);
export const qadd = (a: Q, b: Q): Q => q(a[0] * b[1] + b[0] * a[1], a[1] * b[1]);
export const qsub = (a: Q, b: Q): Q => q(a[0] * b[1] - b[0] * a[1], a[1] * b[1]);
export const qmul = (a: Q, b: Q): Q => q(a[0] * b[0], a[1] * b[1]);
export const qdiv = (a: Q, b: Q): Q => q(a[0] * b[1], a[1] * b[0]);
export const qinv = (a: Q): Q => q(a[1], a[0]);
export const qval = (a: Q) => a[0] / a[1];
export const qstr = (a: Q) => mixed(a[0], a[1]);
export const qeq = (a: Q, b: Q) => a[0] === b[0] && a[1] === b[1];

/** Options from rationals rendered with `f` (default mixed number); non-positive candidates are skipped. */
export function qOpts(ans: Q, cands: Q[], f: (x: Q) => string = qstr): Opts {
  return textOpts(
    f(ans),
    cands.filter((c) => c[1] > 0 && c[0] > 0 && Number.isFinite(c[0] / c[1])).map(f),
  );
}

// ---------------------------------------------------------------- misc

export const ordinal = (n: number) => {
  const s = n % 100 >= 11 && n % 100 <= 13 ? "th" : ["th", "st", "nd", "rd"][n % 10] ?? "th";
  return `${n}${n % 10 > 3 ? "th" : s}`;
};
export const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);
/** distinct names */
export const names = (r: Rng, n: number, pool: readonly string[] = PEOPLE) => r.pickN(pool, n);

/** Integer options restricted to [lo, hi]: classic-mistake candidates first, then answer ± k. */
export function intOpts(ans: number, cands: number[], lo: number, hi: number, f: (x: number) => string = num): Opts {
  const answer = f(ans);
  const seen = new Set([norm(answer)]);
  const wrong: string[] = [];
  const add = (x: number) => {
    if (wrong.length >= 3 || !Number.isInteger(x) || x < lo || x > hi) return;
    const s = f(x);
    const k = norm(s);
    if (seen.has(k)) return;
    seen.add(k);
    wrong.push(s);
  };
  cands.forEach(add);
  for (let k = 1; wrong.length < 3 && k <= hi - lo + 1; k++) {
    add(ans + k);
    add(ans - k);
  }
  return { answer, wrong };
}

/** minutes after midnight -> "9:05 AM" */
export function clock12(min: number): string {
  const m = ((min % 1440) + 1440) % 1440;
  const h = Math.floor(m / 60);
  const mm = m % 60;
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${String(mm).padStart(2, "0")} ${h < 12 ? "AM" : "PM"}`;
}
