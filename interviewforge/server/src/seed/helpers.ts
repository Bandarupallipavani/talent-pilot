import type { QuestionInput } from "../bank/schema";

type Round = QuestionInput["round_key"];
interface Extra {
  concept: string;
  why: string;
  mistakes?: string[];
  edge?: string[];
  tip?: string;
  follow?: string[];
  companies?: string[];
  year?: number;
  brute?: string;
  optimal?: string;
  complexity?: string;
}

export function mcq(id: string, round: Round, topic: string, subtopic: string, difficulty: number, prompt: string, options: string[], correct: number, e: Extra): QuestionInput {
  return {
    external_id: id,
    role_key: "any",
    round_key: round,
    topic,
    subtopic,
    difficulty,
    qtype: "mcq",
    companies: e.companies ?? [],
    year_asked: e.year ?? null,
    prompt,
    options,
    correct_answer: String(correct),
    explanation: { concept: e.concept, why: e.why, edge_cases: e.edge ?? [], brute_force: e.brute ?? "", optimal: e.optimal ?? "", complexity: e.complexity ?? "" },
    common_mistakes: e.mistakes ?? [],
    follow_ups: e.follow ?? [],
    phrasing_tip: e.tip ?? "",
    key_points: [],
    code_spec: null,
  };
}

export function open(
  id: string,
  round: Round,
  qtype: "short" | "design" | "behavioral",
  topic: string,
  subtopic: string,
  difficulty: number,
  prompt: string,
  modelAnswer: string,
  keyPoints: string[],
  e: Extra,
): QuestionInput {
  return {
    external_id: id,
    role_key: "any",
    round_key: round,
    topic,
    subtopic,
    difficulty,
    qtype,
    companies: e.companies ?? [],
    year_asked: e.year ?? null,
    prompt,
    options: null,
    correct_answer: modelAnswer,
    explanation: { concept: e.concept, why: e.why, edge_cases: e.edge ?? [], brute_force: e.brute ?? "", optimal: e.optimal ?? "", complexity: e.complexity ?? "" },
    common_mistakes: e.mistakes ?? [],
    follow_ups: e.follow ?? [],
    phrasing_tip: e.tip ?? "",
    key_points: keyPoints,
    code_spec: null,
  };
}

export interface CodingSeed extends QuestionInput {
  reference_python: string;
}

export function coding(
  id: string,
  topic: string,
  subtopic: string,
  difficulty: number,
  prompt: string,
  names: { js: string; py: string },
  signature: { javascript: string; python: string },
  tests: { input: unknown[]; expected: unknown; hidden?: boolean; compare?: "exact" | "unordered" | "float" }[],
  referencePython: string,
  e: Extra,
): CodingSeed {
  return {
    external_id: id,
    role_key: "any",
    round_key: "coding",
    topic,
    subtopic,
    difficulty,
    qtype: "code",
    companies: e.companies ?? [],
    year_asked: e.year ?? null,
    prompt,
    options: null,
    correct_answer: `Optimal approach: ${e.optimal ?? ""}\n\nReference solution (Python):\n\`\`\`python\n${referencePython}\n\`\`\`\n`,
    explanation: { concept: e.concept, why: e.why, edge_cases: e.edge ?? [], brute_force: e.brute ?? "", optimal: e.optimal ?? "", complexity: e.complexity ?? "" },
    common_mistakes: e.mistakes ?? [],
    follow_ups: e.follow ?? [],
    phrasing_tip: e.tip ?? "",
    key_points: [],
    code_spec: { function_name: names.py, function_names: { javascript: names.js, python: names.py }, signature, tests: tests.map((t) => ({ ...t, hidden: t.hidden ?? false })) },
    reference_python: referencePython,
  };
}

/**
 * Compact authoring helpers. For `M`, the FIRST option is the correct one —
 * the seed index shuffles options deterministically per id before storing.
 */
export const M =
  (round: "aptitude" | "technical_mcq") =>
  (id: string, topic: string, subtopic: string, difficulty: number, prompt: string, options: string[], concept: string, why: string, e: Partial<Extra> = {}) =>
    mcq(id, round, topic, subtopic, difficulty, prompt, options, 0, { concept, why, ...e });

/** Short technical-interview question with a model answer and rubric key points. */
export const S = (id: string, topic: string, subtopic: string, difficulty: number, prompt: string, answer: string, keyPoints: string[], concept: string, why: string, e: Partial<Extra> = {}) =>
  open(id, "technical_interview", "short", topic, subtopic, difficulty, prompt, answer, keyPoints, { concept, why, ...e });

/** Whiteboard design question. */
export const D = (id: string, topic: string, subtopic: string, difficulty: number, prompt: string, answer: string, keyPoints: string[], concept: string, why: string, e: Partial<Extra> = {}) =>
  open(id, "system_design", "design", topic, subtopic, difficulty, prompt, answer, keyPoints, { concept, why, ...e });
