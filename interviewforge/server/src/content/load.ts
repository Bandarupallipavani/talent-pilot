import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { QuestionInput } from "../bank/schema";
import { mcq } from "../seed/helpers";
import { GENERATORS } from "./generators";
import { ItemSchema, LessonSchema, MCQ_TOPICS, type Item, type Lesson } from "./format";

export const CONTENT_DIR = path.dirname(fileURLToPath(import.meta.url));
const BANK_DIR = path.join(CONTENT_DIR, "bank");
const LESSON_DIR = path.join(CONTENT_DIR, "lessons");

const readJson = (file: string) => JSON.parse(fs.readFileSync(file, "utf8"));

/** Raw items for one topic: hand-written parts first, then generated ones. Throws on schema errors. */
export function topicItems(slug: string): { file: string; item: Item }[] {
  const out: { file: string; item: Item }[] = [];
  const dir = path.join(BANK_DIR, slug);
  if (fs.existsSync(dir)) {
    for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json")).sort()) {
      const arr = readJson(path.join(dir, f));
      if (!Array.isArray(arr)) throw new Error(`${slug}/${f}: expected a JSON array`);
      arr.forEach((raw, i) => {
        const r = ItemSchema.safeParse(raw);
        if (!r.success) throw new Error(`${slug}/${f}[${i}] ${raw?.id ?? ""}: ${r.error.issues.map((x) => `${x.path.join(".")}: ${x.message}`).join("; ")}`);
        out.push({ file: `${slug}/${f}`, item: r.data });
      });
    }
  }
  const gen = GENERATORS[slug];
  if (gen) for (const item of gen()) out.push({ file: `generators/${slug}`, item: ItemSchema.parse(item) });
  return out;
}

export function toQuestion(item: Item, topic: string, round: "aptitude" | "technical_mcq"): QuestionInput {
  return mcq(item.id, round, topic, item.subtopic, item.difficulty, item.prompt, item.options, 0, {
    concept: item.concept,
    why: item.why,
    mistakes: item.mistakes,
    tip: item.tip,
    follow: item.follow,
    companies: [...(item.important ? ["most-asked"] : []), ...(item.companies ?? [])],
  });
}

/** Every content-bank MCQ as a seedable question (first option correct; the seed shuffles). */
export function contentQuestions(): QuestionInput[] {
  return MCQ_TOPICS.flatMap(({ topic, slug, round }) => topicItems(slug).map(({ item }) => toQuestion(item, topic, round)));
}

let lessonCache: Map<string, Lesson> | null = null;
/** Lessons keyed by topic slug (cached; they're static files). */
export function lessons(): Map<string, Lesson> {
  if (lessonCache) return lessonCache;
  const m = new Map<string, Lesson>();
  if (fs.existsSync(LESSON_DIR)) {
    for (const f of fs.readdirSync(LESSON_DIR).filter((x) => x.endsWith(".json"))) {
      const r = LessonSchema.safeParse(readJson(path.join(LESSON_DIR, f)));
      if (r.success) m.set(f.replace(/\.json$/, ""), r.data);
      else console.warn(`[content] lesson ${f} is invalid and was skipped: ${r.error.issues[0]?.message}`);
    }
  }
  lessonCache = m;
  return m;
}
