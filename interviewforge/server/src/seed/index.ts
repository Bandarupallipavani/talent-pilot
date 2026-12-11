import type { QuestionInput } from "../bank/schema";
import { contentQuestions } from "../content/load";
import { LEGACY_QUESTIONS, codingQuestions } from "./legacy";

/** Deterministic option shuffle per question id, so the correct answer isn't always "A". */
function shuffled(q: QuestionInput): QuestionInput {
  if (q.qtype !== "mcq" || !q.options) return q;
  let h = 2166136261;
  for (const c of q.external_id ?? q.prompt) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  const rand = () => ((h = Math.imul(h ^ (h >>> 15), 2246822507) >>> 0) / 2 ** 32);
  const idx = q.options.map((_, i) => i);
  for (let i = idx.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [idx[i], idx[j]] = [idx[j], idx[i]];
  }
  const correct = Number(q.correct_answer);
  return { ...q, options: idx.map((i) => q.options![i]), correct_answer: String(idx.indexOf(correct)) };
}

/** Everything the seed loads: the TypeScript bank plus the JSON content bank (src/content). */
export const SEED_QUESTIONS: QuestionInput[] = [...LEGACY_QUESTIONS, ...contentQuestions()].map(shuffled);

export { codingQuestions };
