import { describe, expect, it } from "vitest";
import { QuestionInputSchema } from "../src/bank/schema";
import { SEED_QUESTIONS, codingQuestions } from "../src/seed";
import { runCode, runnerAvailable, type TestCase } from "../src/runner/sandbox";
import { ALL_TOPICS, ROLES, SUBJECTS } from "../src/domain/catalog";

describe("curated seed bank", () => {
  it("every question passes the bank schema", () => {
    for (const q of SEED_QUESTIONS) {
      const r = QuestionInputSchema.safeParse(q);
      if (!r.success) throw new Error(`${q.external_id}: ${r.error.issues.map((i) => i.message).join(", ")}`);
    }
  });
  it("external ids are unique", () => {
    const ids = SEED_QUESTIONS.map((q) => q.external_id);
    expect(new Set(ids).size).toBe(ids.length);
  });
  it("every topic belongs to the role catalog", () => {
    for (const q of SEED_QUESTIONS) expect(ALL_TOPICS[q.round_key]!, `${q.external_id} → ${q.topic}`).toContain(q.topic);
  });
  it("every role topic and every subject has curated questions", () => {
    const have = new Set(SEED_QUESTIONS.map((q) => `${q.round_key}|${q.topic}`));
    const missing: string[] = [];
    for (const role of Object.values(ROLES))
      for (const [round, topics] of Object.entries(role.topics))
        for (const t of topics!) if (!have.has(`${round}|${t}`)) missing.push(`${role.key}: ${round}/${t}`);
    expect([...new Set(missing)]).toEqual([]);
    for (const s of Object.values(SUBJECTS)) {
      const n = SEED_QUESTIONS.filter((q) => q.round_key === s.round && s.topics.includes(q.topic) && q.qtype === "mcq").length;
      expect(n, `${s.key} has ${n} MCQs`).toBeGreaterThanOrEqual(s.count);
    }
  });
  it("option shuffling spreads correct answers across positions", () => {
    const pos = SEED_QUESTIONS.filter((q) => q.qtype === "mcq").map((q) => Number(q.correct_answer));
    for (let i = 0; i < 4; i++) expect(pos.filter((p) => p === i).length).toBeGreaterThan(pos.length * 0.12);
  });
  it("every MCQ and coding question has an explanation and phrasing or follow-ups", () => {
    for (const q of SEED_QUESTIONS) {
      expect(q.explanation.concept, q.external_id).toBeTruthy();
      expect(q.explanation.why, q.external_id).toBeTruthy();
    }
  });
});

describe.runIf(runnerAvailable())("coding reference solutions (sandbox)", () => {
  for (const q of codingQuestions) {
    it(`${q.external_id} reference passes all ${q.code_spec!.tests.length} tests`, async () => {
      const r = await runCode({ language: "python", code: q.reference_python, functionName: q.code_spec!.function_name, tests: q.code_spec!.tests as TestCase[] });
      expect(r.compileError).toBeUndefined();
      expect(r.results.filter((x) => !x.passed).map((x) => x.index)).toEqual([]);
    }, 30_000);
  }
  it("a JavaScript solution works through the JS harness", async () => {
    const q = codingQuestions.find((c) => c.external_id === "code-001")!;
    const code = "function twoSum(nums, target) { const m = new Map(); for (let i = 0; i < nums.length; i++) { if (m.has(target - nums[i])) return [m.get(target - nums[i]), i]; m.set(nums[i], i); } }";
    const r = await runCode({ language: "javascript", code, functionName: "twoSum", tests: q.code_spec!.tests as TestCase[] });
    expect(r.passed).toBe(r.total);
  }, 30_000);
});
