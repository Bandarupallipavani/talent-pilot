import type { RoundDef } from "./catalog";
import type { QuestionRow } from "../bank/schema";
import type { RunResult } from "../runner/sandbox";

/**
 * Deterministic grading. MCQs and code are always graded here (no AI cost).
 * Open answers use AI when available; this module is the fallback (rubric keyword coverage + style signals),
 * so the platform keeps working when the API is down or the user's AI budget is spent.
 */

export type Verdict = "correct" | "partial" | "incorrect";
export interface Scores {
  accuracy: number;
  depth: number;
  communication: number;
  confidence: number;
}
export interface Explanation {
  concept: string;
  why: string;
  common_mistakes: string[];
  edge_cases: string[];
  brute_force: string;
  optimal: string;
  complexity: string;
}
export interface Evaluation {
  verdict: Verdict;
  scores: Scores;
  overall: number; // 0..1, weighted by round
  model_answer: string;
  correct_option?: number;
  chosen_option?: number;
  explanation: Explanation;
  phrasing_tip: string;
  improvement: string;
  interviewer_reaction: string;
  follow_up: string | null;
  weak_signal: string;
  key_points_hit?: string[];
  key_points_missed?: string[];
  tests?: { passed: number; total: number; compile_error?: string; timed_out?: boolean };
  source: "ai" | "rules";
  late?: boolean;
  /** true when neither AI nor a rubric was available — shown as "not scored" and excluded from the round score */
  ungraded?: boolean;
}

export const clamp10 = (x: number) => Math.max(0, Math.min(10, Math.round(x * 10) / 10));

export function overallFor(scores: Scores, round: RoundDef): number {
  const w = round.weights;
  const tot = w.accuracy + w.depth + w.communication + w.confidence;
  return (w.accuracy * scores.accuracy + w.depth * scores.depth + w.communication * scores.communication + w.confidence * scores.confidence) / (10 * tot);
}

export const verdictFrom = (accuracy: number): Verdict => (accuracy >= 8 ? "correct" : accuracy >= 4 ? "partial" : "incorrect");

export function explanationOf(q: QuestionRow | null): Explanation {
  const e: any = q?.explanation ?? {};
  return {
    concept: e.concept ?? "",
    why: e.why ?? "",
    common_mistakes: q?.common_mistakes ?? [],
    edge_cases: e.edge_cases ?? [],
    brute_force: e.brute_force ?? "",
    optimal: e.optimal ?? "",
    complexity: e.complexity ?? "",
  };
}

// ------------------------------------------------------------------ MCQ

export type Confidence = "sure" | "unsure" | "guess";

/** Confidence is calibration: being sure and right is best; being sure and wrong is worst. */
export function gradeMCQ(q: QuestionRow, choice: number | null, confidence: Confidence, round: RoundDef): Evaluation {
  const correct = Number(q.correct_answer);
  const isRight = choice === correct;
  const calib: Record<Confidence, [number, number]> = { sure: [10, 2], unsure: [7, 5], guess: [5, 6] };
  const scores: Scores = { accuracy: isRight ? 10 : 0, depth: isRight ? 10 : 0, communication: 0, confidence: calib[confidence][isRight ? 0 : 1] };
  const opt = (i: number) => `${String.fromCharCode(65 + i)}. ${q.options?.[i] ?? ""}`;
  return {
    verdict: isRight ? "correct" : "incorrect",
    scores,
    overall: overallFor(scores, round),
    model_answer: opt(correct),
    correct_option: correct,
    chosen_option: choice ?? undefined,
    explanation: explanationOf(q),
    phrasing_tip: q.phrasing_tip,
    improvement: isRight
      ? confidence === "sure"
        ? "Solid. Move faster on questions like this to bank time for harder ones."
        : "You got it right but weren't sure — revise the concept so you can answer with confidence."
      : choice == null
        ? "You skipped this one. In a real test, eliminate obviously wrong options and make an informed guess when there's no negative marking."
        : `Revisit "${q.subtopic || q.topic}": ${q.common_mistakes[0] ?? "work out why the correct option holds and the one you chose fails."}`,
    interviewer_reaction: "",
    follow_up: null,
    weak_signal: isRight ? "" : `Missed ${q.topic}${q.subtopic ? ` / ${q.subtopic}` : ""}`,
    source: "rules",
  };
}

// ------------------------------------------------------------------ text heuristics

const STOP = new Set(
  "a an the and or but if then else of to in on at by for with from as is are was were be been being it its this that these those there their they them we you your i me my our can could should would will shall may might must do does did done not no yes so such than too very just also into over under about after before between through during each other some any all most more less few many much own same only both either neither which who whom whose what when where why how".split(
    " ",
  ),
);
const stem = (w: string) => (w.length > 4 ? w.replace(/ies$/, "y").replace(/(ing|ed|es|s|ly)$/, "") : w).slice(0, 6);
export const contentWords = (t: string) =>
  (t.toLowerCase().match(/[a-z0-9+#.]+/g) ?? []).map((w) => w.replace(/\.+$/, "")).filter((w) => w.length > 2 && !STOP.has(w));

export function coverage(answer: string, point: string): number {
  const ans = new Set(contentWords(answer).map(stem));
  const pw = [...new Set(contentWords(point).map(stem))];
  if (!pw.length) return 0;
  return pw.filter((w) => ans.has(w)).length / pw.length;
}

const FILLERS = /\b(um+|uh+|erm|basically|actually|you know|kind of|sort of)\b/gi;
const HEDGES = /\b(i think|i guess|maybe|not sure|probably|i don't know|i dont know|perhaps|might be)\b/gi;
const REASONING = /\b(because|therefore|trade-?off|however|whereas|edge case|complexity|o\(|scal|bottleneck|for example|e\.g\.|instead)\b/gi;
const STRUCTURE = /\b(first(ly)?|second(ly)?|then|next|finally|in summary|to summari[sz]e|step \d)\b|^\s*[-*\d]+[.)]?\s/gim;

export interface TextSignals {
  words: number;
  fillers: number;
  hedges: number;
  reasoning: number;
  structure: number;
}
export function signals(answer: string): TextSignals {
  return {
    words: (answer.match(/\S+/g) ?? []).length,
    fillers: (answer.match(FILLERS) ?? []).length,
    hedges: (answer.match(HEDGES) ?? []).length,
    reasoning: (answer.match(REASONING) ?? []).length,
    structure: (answer.match(STRUCTURE) ?? []).length,
  };
}

const STAR = {
  situation: /\b(when|during|at my|in my|project|internship|semester|team|college|company|once)\b/i,
  task: /\b(needed to|had to|goal|responsib|task|deadline|asked to|challenge)\b/i,
  action: /\b(i (built|led|decided|implemented|wrote|designed|spoke|organi[sz]ed|created|fixed|proposed|took)|my approach|i started)\b/i,
  result: /\b(result|improv|reduc|increas|delivered|launched|saved|learn(ed|t)|\d+ ?%|\d+x|on time)\b/i,
};

export function gradeTextHeuristic(q: QuestionRow | null, answer: string, round: RoundDef, opts: { prompt: string; isFollowUp: boolean }): Evaluation {
  const a = answer.trim();
  const sig = signals(a);
  const behavioral = q?.qtype === "behavioral" || round.key === "hr" || round.key === "managerial";
  const points = q?.key_points?.length ? q.key_points : [];
  const hit: string[] = [];
  const missed: string[] = [];
  let cov: number;
  if (points.length) {
    // Partial credit per rubric point: half the point's key words earns the full point.
    let credit = 0;
    for (const p of points) {
      const c = coverage(a, p);
      credit += Math.min(1, c / 0.5);
      (c >= 0.5 ? hit : missed).push(p);
    }
    cov = credit / points.length;
  } else if (q?.correct_answer) {
    const ref = [...new Set(contentWords(q.correct_answer).map(stem))].slice(0, 20);
    const ans = new Set(contentWords(a).map(stem));
    cov = ref.length ? ref.filter((w) => ans.has(w)).length / ref.length : 0.5;
  } else {
    cov = Math.min(1, sig.words / 120) * 0.6; // ad-hoc question with no rubric: credit effort only
  }

  let starHits = 0;
  if (behavioral) starHits = Object.values(STAR).filter((r) => r.test(a)).length;

  const lengthFactor = Math.min(1, sig.words / (behavioral ? 120 : 70));
  let accuracy = behavioral ? (cov * 0.6 + (starHits / 4) * 0.4) * 10 : cov * 10;
  let depth = (lengthFactor * 0.5 + Math.min(1, sig.reasoning / 3) * 0.5) * 10;
  if (behavioral) depth = (lengthFactor * 0.4 + (starHits / 4) * 0.6) * 10;
  const tooShort = sig.words < 12;
  const tooLong = sig.words > 450;
  let communication = 7 + Math.min(2, sig.structure) - Math.min(3, sig.fillers * 0.5) - (tooShort ? 3 : 0) - (tooLong ? 1.5 : 0);
  let confidence = 8.5 - Math.min(5, sig.hedges * 1.2) - (tooShort ? 2 : 0);
  if (!a) accuracy = depth = communication = confidence = 0;

  const scores: Scores = { accuracy: clamp10(accuracy), depth: clamp10(depth), communication: clamp10(communication), confidence: clamp10(confidence) };
  const verdict = verdictFrom(scores.accuracy);

  let improvement: string;
  if (!a) improvement = "Give an answer even if you're unsure — interviewers grade reasoning, not just the final answer.";
  else if (behavioral && starHits < 4) {
    const missing = Object.keys(STAR).filter((k) => !STAR[k as keyof typeof STAR].test(a));
    improvement = `Structure it with STAR — your answer is missing the ${missing.join(" and ")} part${missing.length > 1 ? "s" : ""}. End with a measurable result.`;
  } else if (missed.length) improvement = `Cover this point explicitly: "${missed[0]}".`;
  else if (sig.hedges > 1) improvement = "Drop hedging phrases like 'I think' / 'maybe' — state your answer, then your reasoning.";
  else if (sig.reasoning < 1 && !behavioral) improvement = "Explain the 'why' — mention a trade-off or an edge case to show depth.";
  else improvement = "Good coverage. Tighten it into a 3-part answer: definition, how it works, when you'd use it.";

  return {
    verdict,
    scores,
    overall: overallFor(scores, round),
    model_answer: q?.correct_answer ?? "",
    explanation: explanationOf(q),
    phrasing_tip: q?.phrasing_tip ?? "",
    improvement,
    interviewer_reaction: "",
    follow_up: null,
    weak_signal: verdict === "correct" ? "" : `Weak on ${q?.topic ?? "this topic"}${missed[0] ? `: ${missed[0]}` : ""}`,
    key_points_hit: hit,
    key_points_missed: missed,
    source: "rules",
  };
}

// ------------------------------------------------------------------ code

export function gradeCode(q: QuestionRow, code: string, run: RunResult, round: RoundDef): Evaluation {
  const ratio = run.total ? run.passed / run.total : 0;
  const sig = signals(code);
  const hasComments = /(#|\/\/|\/\*)/.test(code);
  const scores: Scores = {
    accuracy: clamp10(ratio * 10),
    depth: clamp10(ratio === 1 ? 7 : ratio * 6),
    communication: clamp10(code.trim() ? 6 + (hasComments ? 1.5 : 0) + (sig.words > 8 ? 0.5 : 0) : 0),
    confidence: clamp10(code.trim() ? 7 : 0),
  };
  const firstFail = run.results.find((r) => !r.passed && !r.hidden);
  const hiddenFails = run.results.filter((r) => !r.passed && r.hidden).length;
  let improvement: string;
  if (run.compileError) improvement = `Your code didn't run: ${run.compileError.split("\n")[0]}. Run the sample tests before submitting.`;
  else if (ratio === 1) improvement = "All tests pass. Be ready to state the time/space complexity and how you'd handle 10x larger input.";
  else if (firstFail) improvement = `Failing on input ${JSON.stringify(firstFail.input)} — expected ${JSON.stringify(firstFail.expected)}, got ${JSON.stringify(firstFail.actual)}. Trace that case by hand.`;
  else improvement = `${hiddenFails} hidden test${hiddenFails > 1 ? "s" : ""} fail — think about edge cases: ${explanationOf(q).edge_cases.slice(0, 3).join(", ") || "empty input, duplicates, negatives, very large input"}.`;

  return {
    verdict: ratio === 1 ? "correct" : ratio >= 0.4 ? "partial" : "incorrect",
    scores,
    overall: overallFor(scores, round),
    model_answer: q.correct_answer,
    explanation: explanationOf(q),
    phrasing_tip: q.phrasing_tip,
    improvement,
    interviewer_reaction: "",
    follow_up: null,
    weak_signal: ratio < 1 ? `Coding: ${q.subtopic || q.topic} — ${run.compileError ? "code did not run" : `${run.passed}/${run.total} tests`}` : "",
    tests: { passed: run.passed, total: run.total, compile_error: run.compileError, timed_out: run.timedOut },
    source: "rules",
  };
}

/** Generic cross-questions for coding rounds when AI can't tailor one — each with a rubric so rule-based grading is meaningful. */
export const CODING_CROSS_QUESTIONS: { prompt: string; reference: string; key_points: string[] }[] = [
  {
    prompt: "Walk me through the time and space complexity of your solution. Why is it that?",
    reference: "State the time complexity in Big-O, then the extra space, and justify both by pointing at what dominates: e.g. 'O(n) time because each element is visited once, O(n) space for the hash map in the worst case'.",
    key_points: ["time complexity", "space complexity", "because each element is processed / what dominates the cost"],
  },
  {
    prompt: "What if the input were 10x — or 1000x — larger? What would break first, and how would you change the approach?",
    reference: "Identify the first bottleneck (time limit, memory, recursion depth), then propose a concrete change: a better algorithm or data structure, streaming/chunking input that doesn't fit in memory, iterative instead of recursive, or distributing the work.",
    key_points: ["identifies the bottleneck: time, memory or recursion depth", "proposes a better algorithm or data structure", "streaming, chunking, batching or distributing large input"],
  },
  {
    prompt: "Which edge cases did you consider, and which ones would you add tests for?",
    reference: "Name concrete edge cases for this problem — empty input, a single element, duplicates, negative or zero values, very large values, already-sorted or reversed input — and say how the code handles each.",
    key_points: ["empty input", "single element or minimum size", "duplicates, negative or extreme values", "how the code handles them / tests added"],
  },
  {
    prompt: "Why did you choose this approach over a brute-force one? What's the trade-off?",
    reference: "Contrast with brute force (its complexity), explain what the chosen approach saves, and name the cost — usually extra memory or code complexity — and when brute force might still be acceptable.",
    key_points: ["brute force complexity", "what the chosen approach improves", "trade-off: extra memory or complexity"],
  },
];
