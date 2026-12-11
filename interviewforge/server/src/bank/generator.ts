import { generateQuestions, validateQuestion, type GeneratedQuestion } from "../ai/tasks";
import { insertQuestion, recentPrompts } from "./questions";
import { QuestionInputSchema, type QuestionInput } from "./schema";
import { runCode, type TestCase } from "../runner/sandbox";
import { ROLES, type QType, type RoundKey } from "../domain/catalog";
import { kv } from "../redis";

/**
 * Generate → validate (second AI pass) → verify code against the sandbox → dedupe → save to the shared bank.
 * Approved items become available to every user; low-confidence items go to the admin review queue.
 */
export interface GenerateRequest {
  userId: string | null;
  roleKey: string;
  round: RoundKey;
  topic: string;
  difficulty: number;
  qtype: QType;
  count?: number;
  company?: string;
  companyStyle?: string;
}

export interface GenerateOutcome {
  approved: string[];
  pending: string[];
  rejected: number;
  duplicates: number;
}

const parseJSON = (s: string) => {
  try {
    return JSON.parse(s);
  } catch {
    return undefined;
  }
};

function toInput(g: GeneratedQuestion, r: GenerateRequest): QuestionInput | null {
  const code =
    r.qtype === "code" && g.code
      ? {
          function_name: g.code.function_name,
          function_names: { python: g.code.function_name, javascript: g.code.function_name },
          signature: { javascript: g.code.js_signature, python: g.code.python_signature },
          tests: g.code.tests
            .map((t) => ({ input: parseJSON(t.input), expected: parseJSON(t.expected), hidden: t.hidden }))
            .filter((t) => Array.isArray(t.input) && t.expected !== undefined),
        }
      : null;
  const parsed = QuestionInputSchema.safeParse({
    role_key: r.roleKey,
    round_key: r.round,
    topic: r.topic,
    subtopic: g.subtopic,
    difficulty: r.difficulty,
    qtype: r.qtype,
    companies: r.company ? [r.company] : [],
    prompt: g.prompt,
    options: r.qtype === "mcq" ? g.options : null,
    correct_answer: g.correct_answer,
    explanation: { concept: g.concept, why: g.why, edge_cases: g.edge_cases, brute_force: g.brute_force, optimal: g.optimal, complexity: g.complexity },
    common_mistakes: g.common_mistakes,
    follow_ups: g.follow_ups,
    phrasing_tip: g.phrasing_tip,
    key_points: g.key_points,
    code_spec: code,
  });
  return parsed.success ? parsed.data : null;
}

export async function generateAndStore(r: GenerateRequest): Promise<GenerateOutcome> {
  // one generation per (round, topic, difficulty) at a time across the cluster, to avoid stampedes
  const lockKey = `genlock:${r.round}:${r.topic}:${r.difficulty}:${r.qtype}`;
  if ((await kv.incrBy(lockKey, 1, 90)) > 1) return { approved: [], pending: [], rejected: 0, duplicates: 0 };

  const out: GenerateOutcome = { approved: [], pending: [], rejected: 0, duplicates: 0 };
  try {
    const avoid = await recentPrompts(r.round, r.topic);
    const gen = await generateQuestions({
      userId: r.userId,
      roleLabel: ROLES[r.roleKey]?.label ?? "Software Engineer",
      round: r.round,
      topic: r.topic,
      difficulty: r.difficulty,
      qtype: r.qtype,
      count: r.count ?? 3,
      company: r.company,
      companyStyle: r.companyStyle,
      avoid,
    });

    for (const g of gen.questions) {
      const input = toInput(g, r);
      if (!input) {
        out.rejected++;
        continue;
      }
      // Coding questions: the reference solution must pass every generated test inside the sandbox.
      if (input.qtype === "code" && input.code_spec) {
        const run = await runCode({
          language: "python",
          code: g.code!.reference_solution_python,
          functionName: input.code_spec.function_name,
          tests: input.code_spec.tests as TestCase[],
        });
        if (!run.ok) {
          out.rejected++;
          continue;
        }
      }
      const v = await validateQuestion({ userId: r.userId, question: g, qtype: r.qtype, topic: r.topic, difficulty: r.difficulty });
      if (!v.approved && !v.corrected_answer) {
        out.rejected++;
        continue;
      }
      if (v.corrected_answer && !v.approved) input.correct_answer = v.corrected_answer;
      const status = v.approved && v.confidence >= 0.8 && v.issues.length === 0 ? "approved" : "pending";
      const res = await insertQuestion(input, { source: "ai", status, validation: v, createdBy: null });
      if (!res.id) out.duplicates++;
      else if (status === "approved") out.approved.push(res.id);
      else out.pending.push(res.id);
    }
  } finally {
    await kv.del(lockKey);
  }
  return out;
}
