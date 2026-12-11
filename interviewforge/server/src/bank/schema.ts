import { z } from "zod";

/** Canonical shape of a question entering the bank (curated seed, admin upload, or AI generation). */
export const TestCaseSchema = z.object({
  input: z.array(z.any()),
  expected: z.any(),
  hidden: z.boolean().optional().default(false),
  compare: z.enum(["exact", "unordered", "float"]).optional(),
});

export const CodeSpecSchema = z.object({
  function_name: z.string().regex(/^[A-Za-z_][A-Za-z0-9_]*$/),
  // language-specific names default to function_name (e.g. two_sum vs twoSum)
  function_names: z.object({ javascript: z.string().optional(), python: z.string().optional() }).optional(),
  signature: z.object({ javascript: z.string(), python: z.string() }),
  tests: z.array(TestCaseSchema).min(1),
});

export const ExplanationSchema = z.object({
  concept: z.string().default(""),
  why: z.string().default(""),
  edge_cases: z.array(z.string()).default([]),
  brute_force: z.string().default(""),
  optimal: z.string().default(""),
  complexity: z.string().default(""),
});

export const QuestionInputSchema = z
  .object({
    external_id: z.string().max(120).optional(),
    role_key: z.string().default("any"),
    round_key: z.enum(["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr"]),
    topic: z.string().min(1).max(80),
    subtopic: z.string().max(120).default(""),
    difficulty: z.coerce.number().int().min(1).max(4),
    qtype: z.enum(["mcq", "short", "code", "design", "behavioral"]),
    companies: z.array(z.string()).default([]),
    year_asked: z.coerce.number().int().min(1990).max(2100).optional().nullable(),
    prompt: z.string().min(8).max(6000),
    options: z.array(z.string()).optional().nullable(),
    correct_answer: z.string().min(1),
    explanation: ExplanationSchema.default({} as any),
    common_mistakes: z.array(z.string()).default([]),
    follow_ups: z.array(z.string()).default([]),
    phrasing_tip: z.string().default(""),
    key_points: z.array(z.string()).default([]),
    code_spec: CodeSpecSchema.optional().nullable(),
  })
  .superRefine((q, ctx) => {
    if (q.qtype === "mcq") {
      if (!q.options || q.options.length < 2) ctx.addIssue({ code: "custom", path: ["options"], message: "MCQ needs at least 2 options" });
      const idx = Number(q.correct_answer);
      if (!Number.isInteger(idx) || idx < 0 || idx >= (q.options?.length ?? 0))
        ctx.addIssue({ code: "custom", path: ["correct_answer"], message: "MCQ correct_answer must be a 0-based option index" });
    }
    if (q.qtype === "code" && !q.code_spec) ctx.addIssue({ code: "custom", path: ["code_spec"], message: "Coding questions need code_spec with tests" });
  });

export type QuestionInput = z.infer<typeof QuestionInputSchema>;

export interface QuestionRow extends QuestionInput {
  id: string;
  source: "curated" | "ai" | "import";
  status: "approved" | "pending" | "rejected" | "flagged";
  times_served: number;
}

/** Strip answer-bearing fields before sending a question to the client during an attempt. */
export function publicQuestion(q: QuestionRow) {
  return {
    id: q.id,
    round_key: q.round_key,
    topic: q.topic,
    subtopic: q.subtopic,
    difficulty: q.difficulty,
    qtype: q.qtype,
    companies: q.companies,
    year_asked: q.year_asked,
    options: q.qtype === "mcq" ? q.options : null,
    code: q.code_spec
      ? {
          function_name: q.code_spec.function_name,
          function_names: q.code_spec.function_names ?? {},
          signature: q.code_spec.signature,
          sample_tests: q.code_spec.tests.filter((t) => !t.hidden).map((t) => ({ input: t.input, expected: t.expected })),
          total_tests: q.code_spec.tests.length,
        }
      : null,
  };
}
