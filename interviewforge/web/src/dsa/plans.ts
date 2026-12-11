/** 7-day interview plans: curated day-by-day problem sets drawn from the bank, each day with a timer. */
import type { Difficulty, ProblemMeta } from "./data";

export interface PlanDef {
  key: string;
  title: string;
  blurb: string;
  companies: string[];
  difficulties: Difficulty[];
  minutesPerDay: number;
  target: number; // problems across the 7 days (~50 when the bank is large enough)
  days: { title: string; topics: string[] }[];
}

const SERVICE_DAYS = [
  { title: "Arrays & strings", topics: ["Arrays", "Strings"] },
  { title: "Hashing & two pointers", topics: ["Hashing", "Two pointers", "Sliding window"] },
  { title: "Searching & sorting", topics: ["Searching", "Sorting"] },
  { title: "Linked lists, stacks & queues", topics: ["Linked List", "Stack", "Queue"] },
  { title: "Recursion & trees", topics: ["Recursion", "Backtracking", "Trees", "BST"] },
  { title: "DP & greedy", topics: ["Dynamic Programming", "Greedy"] },
  { title: "Maths, bits & mixed mock", topics: ["Math", "Bit manipulation", "Intervals", "Heap", "Graphs"] },
];

export const PLANS: PlanDef[] = [
  {
    key: "infosys-dse",
    title: "Infosys DSE / SP — 7 days",
    blurb: "Service-company coding rounds: solid fundamentals, Basic → Medium, a few Hard on the last days.",
    companies: ["Infosys"],
    difficulties: ["Basic", "Easy", "Medium", "Hard"],
    minutesPerDay: 120,
    target: 50,
    days: SERVICE_DAYS,
  },
  {
    key: "tcs-digital",
    title: "TCS NQT / Digital — 7 days",
    blurb: "Aptitude-style coding: arrays, strings, maths and patterns at Easy–Medium level.",
    companies: ["TCS"],
    difficulties: ["Basic", "Easy", "Medium"],
    minutesPerDay: 90,
    target: 42,
    days: SERVICE_DAYS,
  },
  {
    key: "product-sde1",
    title: "Product company SDE-1 — 7 days",
    blurb: "DSA-heavy loops: Medium and Hard problems across graphs, DP, heaps and trees.",
    companies: ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"],
    difficulties: ["Medium", "Hard", "Advanced"],
    minutesPerDay: 150,
    target: 50,
    days: [
      { title: "Arrays, hashing & windows", topics: ["Arrays", "Hashing", "Sliding window", "Two pointers"] },
      { title: "Binary search & sorting", topics: ["Searching", "Sorting", "Intervals"] },
      { title: "Linked lists & stacks", topics: ["Linked List", "Stack", "Queue"] },
      { title: "Trees & BSTs", topics: ["Trees", "BST", "Trie"] },
      { title: "Graphs", topics: ["Graphs", "Heap"] },
      { title: "Dynamic programming", topics: ["Dynamic Programming", "Backtracking"] },
      { title: "Hard mix & mock", topics: ["Segment tree / Fenwick", "Bit manipulation", "Greedy", "Strings", "Recursion"] },
    ],
  },
];

const ORDER = ["Basic", "Easy", "Medium", "Hard", "Advanced"];

/** Deterministic day lists: company-tagged problems first, then the rest of the topic, easiest first. */
export function planDays(plan: PlanDef, all: ProblemMeta[]): ProblemMeta[][] {
  const perDay = Math.ceil(plan.target / plan.days.length);
  const used = new Set<string>();
  return plan.days.map((day) => {
    const pool = all
      .filter((p) => day.topics.includes(p.topic) && plan.difficulties.includes(p.difficulty) && !used.has(p.id))
      .sort(
        (a, b) =>
          Number(b.companies.some((c) => plan.companies.includes(c))) - Number(a.companies.some((c) => plan.companies.includes(c))) ||
          ORDER.indexOf(a.difficulty) - ORDER.indexOf(b.difficulty) ||
          a.n - b.n,
      )
      .slice(0, perDay)
      .sort((a, b) => ORDER.indexOf(a.difficulty) - ORDER.indexOf(b.difficulty) || a.n - b.n);
    pool.forEach((p) => used.add(p.id));
    return pool;
  });
}

/** "Your level": the hardest tier where you've solved at least 3 problems (or 40% of the tier), moved up one. */
export function levelOf(all: ProblemMeta[], solved: Record<string, string>): Difficulty {
  let level = 0;
  ORDER.forEach((d, i) => {
    const tier = all.filter((p) => p.difficulty === d);
    const done = tier.filter((p) => solved[p.id]).length;
    if (tier.length && (done >= 3 || done / tier.length >= 0.4)) level = Math.min(ORDER.length - 1, i + 1);
  });
  return ORDER[level] as Difficulty;
}
