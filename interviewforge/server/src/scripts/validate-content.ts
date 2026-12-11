/**
 * Validate curated content: lessons + MCQ bank parts + generators.
 *
 *   npx tsx src/scripts/validate-content.ts                 # every topic, progress mode
 *   npx tsx src/scripts/validate-content.ts oop java ...    # only these topic slugs (exact)
 *   npx tsx src/scripts/validate-content.ts --legacy oop    # list the legacy TypeScript questions on a topic
 *   npx tsx src/scripts/validate-content.ts --final ...     # also enforce counts and mix (what "done" means)
 *
 * Errors (always fatal): bad schema, id/prefix/duplicate ids, subtopic not in the lesson, duplicate or
 * near-duplicate prompts, repeated options, positional options ("all of the above"), unbalanced code fences.
 * Targets (fatal only with --final): item count, difficulty mix, share marked important, per-subtopic
 * coverage, and the "correct answer is the longest option" bias.
 */
import fs from "node:fs";
import path from "node:path";
import { SUBJECTS } from "../domain/catalog";
import { ItemSchema, LessonSchema, MCQ_TOPICS, type Item, type Lesson } from "../content/format";
import { CONTENT_DIR } from "../content/load";
import { GENERATORS } from "../content/generators";

const args = process.argv.slice(2);
const final = args.includes("--final");
const filters = args.filter((a) => !a.startsWith("--"));
const topics = MCQ_TOPICS.filter((t) => !filters.length || filters.includes(t.slug));
if (!topics.length) {
  console.error(`No topic matches ${filters.join(", ")}. Slugs: ${MCQ_TOPICS.map((t) => t.slug).join(", ")}`);
  process.exit(2);
}

/** New items each topic needs: 300 per subject, split across the subject's topics. */
export function targetFor(topic: string) {
  const subj = Object.values(SUBJECTS).find((s) => s.topics.includes(topic));
  return subj ? Math.ceil(300 / subj.topics.length) : 300;
}

const norm = (s: string) => s.toLowerCase().replace(/\s+/g, " ").replace(/[^\p{L}\p{N} ]/gu, "").trim();
const tokens = (s: string) => norm(s).split(" ").filter((w) => w.length > 1 || /\d/.test(w));
const words = (s: string) => new Set(tokens(s));
/** consecutive word pairs: two prompts with the same words in a different order (e.g. different reference strings) differ here */
const pairs = (s: string) => {
  const t = tokens(s);
  return new Set(t.slice(1).map((w, i) => `${t[i]} ${w}`));
};
const jaccard = (a: Set<string>, b: Set<string>) => {
  let inter = 0;
  for (const w of a) if (b.has(w)) inter++;
  return inter / (a.size + b.size - inter || 1);
};
const POSITIONAL = /\b(all|none) of (the )?(above|these)\b|\bboth (a|b|1|2)\b|\b(a|b|c|d) (and|&) (a|b|c|d)\b|\boption (a|b|c|d)\b|^(a|b|c|d)[).:]\s/i;

// Prompts already in the TypeScript seed, so new items don't repeat them.
const { LEGACY_QUESTIONS: SEED_QUESTIONS } = await import("../seed/legacy");
const legacyPrompts = new Map<string, string>();
const legacyIds = new Set<string>();
for (const q of SEED_QUESTIONS) {
  legacyPrompts.set(norm(q.prompt), q.external_id ?? "");
  if (q.external_id) legacyIds.add(q.external_id);
}

if (args.includes("--legacy")) {
  for (const { topic, slug } of topics) {
    const qs = SEED_QUESTIONS.filter((q) => q.topic === topic && q.qtype === "mcq");
    console.log(`\n== ${slug}: ${qs.length} legacy MCQs`);
    for (const q of qs) console.log(`- [${q.subtopic}] ${q.prompt.replace(/\s+/g, " ").slice(0, 220)}`);
  }
  process.exit(0);
}

let fatal = 0;
const allIds = new Map<string, string>();
const allPrompts = new Map<string, string>();
const rows: Record<string, string | number>[] = [];

for (const { topic, slug } of topics) {
  const errors: string[] = [];
  const targets: string[] = [];
  const err = (m: string) => errors.length < 60 && errors.push(m);

  // ---- lesson
  let lesson: Lesson | null = null;
  const lessonFile = path.join(CONTENT_DIR, "lessons", `${slug}.json`);
  if (!fs.existsSync(lessonFile)) err(`lesson missing: lessons/${slug}.json`);
  else {
    try {
      const r = LessonSchema.safeParse(JSON.parse(fs.readFileSync(lessonFile, "utf8")));
      if (!r.success) r.error.issues.slice(0, 10).forEach((i) => err(`lesson ${i.path.join(".")}: ${i.message}`));
      else {
        lesson = r.data;
        if (lesson.topic !== topic) err(`lesson topic is "${lesson.topic}", expected "${topic}"`);
        const subs = lesson.sections.map((s) => s.subtopic);
        if (new Set(subs).size !== subs.length) err(`lesson has duplicate subtopic names`);
        for (const s of lesson.sections) {
          if ((s.body.match(/```/g)?.length ?? 0) % 2) err(`lesson section "${s.subtopic}": unbalanced code fence in body`);
          if (s.example && (s.example.match(/```/g)?.length ?? 0) % 2) err(`lesson section "${s.subtopic}": unbalanced code fence in example`);
        }
      }
    } catch (e) {
      err(`lesson is not valid JSON: ${(e as Error).message}`);
    }
  }
  const subtopics = new Set(lesson?.sections.map((s) => s.subtopic) ?? []);

  // ---- items
  const items: { file: string; item: Item }[] = [];
  const dir = path.join(CONTENT_DIR, "bank", slug);
  if (fs.existsSync(dir)) {
    for (const f of fs.readdirSync(dir).filter((x) => x.endsWith(".json")).sort()) {
      let arr: unknown;
      try {
        arr = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
      } catch (e) {
        err(`${f}: not valid JSON: ${(e as Error).message}`);
        continue;
      }
      if (!Array.isArray(arr)) {
        err(`${f}: expected a JSON array`);
        continue;
      }
      if (arr.length > 60) err(`${f}: ${arr.length} items; keep each part to at most 60`);
      arr.forEach((raw: any, i) => {
        const r = ItemSchema.safeParse(raw);
        if (!r.success) err(`${f}[${i}] ${raw?.id ?? ""}: ${r.error.issues.map((x) => `${x.path.join(".")}: ${x.message}`).join("; ")}`);
        else items.push({ file: f, item: r.data });
      });
    }
  }
  const gen = GENERATORS[slug];
  if (gen) {
    try {
      const a = gen();
      const b = gen();
      if (JSON.stringify(a) !== JSON.stringify(b)) err(`generator is not deterministic`);
      a.forEach((raw, i) => {
        const r = ItemSchema.safeParse(raw);
        if (!r.success) err(`generator[${i}] ${raw?.id ?? ""}: ${r.error.issues.map((x) => `${x.path.join(".")}: ${x.message}`).join("; ")}`);
        else items.push({ file: "generator", item: r.data });
      });
    } catch (e) {
      err(`generator threw: ${(e as Error).message}`);
    }
  }

  const sigs: { id: string; w: Set<string>; p: Set<string> }[] = [];
  let longest = 0;
  const diff = [0, 0, 0, 0];
  let important = 0;
  const perSub = new Map<string, number>();
  for (const { file, item } of items) {
    const where = `${file} ${item.id}`;
    if (!item.id.startsWith(`${slug}-`)) err(`${where}: id must start with "${slug}-"`);
    if (allIds.has(item.id) || legacyIds.has(item.id)) err(`${where}: duplicate id (also in ${allIds.get(item.id) ?? "legacy seed"})`);
    allIds.set(item.id, file);
    if (lesson && !subtopics.has(item.subtopic)) err(`${where}: subtopic "${item.subtopic}" is not a section of the lesson`);
    const n = norm(item.prompt);
    const twin = allPrompts.get(n) ?? legacyPrompts.get(n);
    if (twin !== undefined) err(`${where}: same prompt as ${twin || "a legacy question"}`);
    allPrompts.set(n, item.id);
    const text = item.prompt + " " + item.options[0];
    const w = words(text);
    const pw = pairs(text);
    for (const s of sigs) {
      if (jaccard(w, s.w) >= 0.85 && jaccard(pw, s.p) >= 0.6) {
        err(`${where}: near-duplicate of ${s.id}`);
        break;
      }
    }
    sigs.push({ id: item.id, w, p: pw });
    const opts = item.options.map((o) => norm(o));
    if (new Set(opts).size !== 4) err(`${where}: options repeat`);
    if (item.options.some((o) => POSITIONAL.test(o.trim()))) err(`${where}: positional option ("all of the above", "both A and B", "A)") breaks when options are shuffled`);
    if ((item.prompt.match(/```/g)?.length ?? 0) % 2) err(`${where}: unbalanced code fence in prompt`);
    const len = item.options.map((o) => o.length);
    if (len[0] > 1.15 * Math.max(...len.slice(1)) && len[0] - Math.max(...len.slice(1)) > 8) longest++;
    diff[item.difficulty - 1]++;
    if (item.important) important++;
    perSub.set(item.subtopic, (perSub.get(item.subtopic) ?? 0) + 1);
  }

  // ---- targets
  const total = items.length;
  const target = targetFor(topic);
  if (total < target) targets.push(`${total}/${target} items`);
  if (total) {
    const pct = (x: number) => Math.round((100 * x) / total);
    const [d1, d2, d3, d4] = diff.map(pct);
    if (d1 < 15 || d1 > 35 || d2 < 25 || d2 > 45 || d3 < 18 || d3 > 38 || d4 < 8 || d4 > 25) targets.push(`difficulty mix ${d1}/${d2}/${d3}/${d4}% (want ~25/35/25/15)`);
    if (pct(important) < 30) targets.push(`only ${pct(important)}% marked important (want ≥ 30%)`);
    if (pct(longest) > 25) targets.push(`correct option is clearly the longest in ${pct(longest)}% of items (want ≤ 25%)`);
    const minPerSub = Math.max(4, Math.floor(target / (subtopics.size || 1) / 3));
    const thin = [...subtopics].filter((s) => (perSub.get(s) ?? 0) < minPerSub);
    if (thin.length) targets.push(`subtopics under ${minPerSub} items: ${thin.join(", ")}`);
  }

  const ok = !errors.length && (!final || !targets.length);
  if (!ok) fatal++;
  rows.push({ topic: slug, items: total, target, lesson: lesson ? lesson.sections.length + " sections" : "-", status: errors.length ? "ERRORS" : targets.length ? (final ? "INCOMPLETE" : "in progress") : "done" });
  if (errors.length) console.log(`\n✗ ${slug}\n  ${errors.join("\n  ")}`);
  if (targets.length && (final || filters.length)) console.log(`\n${final ? "✗" : "…"} ${slug} targets\n  ${targets.join("\n  ")}`);
}

console.log();
console.table(rows);
process.exit(fatal ? 1 : 0);
