/** Problem bank access: a small index for listing/filtering, and per-topic files fetched lazily. */
export const DIFFICULTIES = ["Basic", "Easy", "Medium", "Hard", "Advanced"] as const;
export type Difficulty = (typeof DIFFICULTIES)[number];

export interface ProblemMeta {
  id: string;
  n: number;
  title: string;
  topic: string;
  /** the pattern (one of the topic's patterns in dsa/problems/_lib.py SUBTOPICS) */
  subtopic?: string;
  difficulty: Difficulty;
  companies: string[];
}
export interface TestCase {
  input: unknown[];
  expected: unknown;
  hidden: boolean;
}
export interface Problem extends ProblemMeta {
  subtopic: string;
  statement: string;
  constraints: string[];
  fn: string;
  params: { name: string; type: string }[];
  ret: string;
  compare: string;
  hint: string;
  approach: string;
  complexity: { time: string; space: string };
  solution: string;
  viz: string;
  signature: string;
  starter: string;
  tests: TestCase[];
}
export interface BankIndex {
  version: number;
  total: number;
  topics: { name: string; slug: string; count: number }[];
  difficulties: Difficulty[];
  problems: ProblemMeta[];
}

let indexP: Promise<BankIndex> | null = null;
const topicP = new Map<string, Promise<Problem[]>>();

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`Couldn't load ${url} (${r.status})`);
  return r.json();
}

export function loadIndex() {
  indexP ??= getJSON<BankIndex>(`${import.meta.env.BASE_URL}dsa-data/index.json`).catch((e) => {
    indexP = null;
    throw e;
  });
  return indexP;
}

export const topicSlug = (t: string) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

export function loadTopic(topic: string) {
  const slug = topicSlug(topic);
  if (!topicP.has(slug)) {
    const p = getJSON<{ problems: Problem[] }>(`${import.meta.env.BASE_URL}dsa-data/${slug}.json`).then((d) => d.problems);
    p.catch(() => topicP.delete(slug));
    topicP.set(slug, p);
  }
  return topicP.get(slug)!;
}

export async function loadProblem(meta: Pick<ProblemMeta, "id" | "topic">) {
  const all = await loadTopic(meta.topic);
  const p = all.find((x) => x.id === meta.id);
  if (!p) throw new Error("Problem not found");
  return p;
}

/** Compact, readable rendering of a JSON value for test boxes. */
export function show(v: unknown, max = 240): string {
  const s = typeof v === "string" ? JSON.stringify(v) : JSON.stringify(v, (_k, x) => (x === undefined ? null : x));
  return s && s.length > max ? s.slice(0, max - 1) + "…" : String(s);
}
export const showArgs = (p: Pick<Problem, "params">, input: unknown[], max = 240) =>
  p.params.map((x, i) => `${x.name} = ${show(input[i], max)}`).join(", ");

export interface PatternGuide {
  name: string;
  idea: string;
  when_to_use: string[];
  template: string;
  complexity: string;
  pitfalls: string[];
  example: string;
}
export interface TopicGuide {
  topic: string;
  summary: string;
  patterns: PatternGuide[];
}

let patternsP: Promise<TopicGuide[]> | null = null;
/** Pattern guides (dsa/patterns/*.json, published by dsa/patterns.py). Empty when not published yet. */
export function loadPatterns() {
  patternsP ??= getJSON<{ topics: TopicGuide[] }>(`${import.meta.env.BASE_URL}dsa-data/patterns.json`)
    .then((d) => d.topics)
    .catch(() => {
      patternsP = null;
      return [] as TopicGuide[];
    });
  return patternsP;
}
