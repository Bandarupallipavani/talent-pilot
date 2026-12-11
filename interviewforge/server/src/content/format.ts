import { z } from "zod";
import { ALL_TOPICS } from "../domain/catalog";

/**
 * Curated content that lives as JSON files (not TypeScript) so it can grow to thousands of items:
 *
 *   src/content/lessons/<topic-slug>.json        one lesson per topic, split into subtopic sections
 *   src/content/bank/<topic-slug>/NN.json        MCQs for that topic, in parts of at most 60
 *   src/content/generators/<topic-slug>.ts       generated aptitude MCQs (same item shape)
 *
 * See AUTHORING.md for the writing rules. `npm run content:check` validates everything.
 */

export const topicSlug = (topic: string) =>
  topic
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");

/** Every MCQ topic (aptitude + technical MCQ), with its round. */
export const MCQ_TOPICS: { topic: string; slug: string; round: "aptitude" | "technical_mcq" }[] = [
  ...ALL_TOPICS.aptitude.map((topic) => ({ topic, slug: topicSlug(topic), round: "aptitude" as const })),
  ...ALL_TOPICS.technical_mcq.map((topic) => ({ topic, slug: topicSlug(topic), round: "technical_mcq" as const })),
];
export const topicBySlug = (slug: string) => MCQ_TOPICS.find((t) => t.slug === slug);

/** Style tags only: we never claim a specific company asked a question. */
export const STYLE_TAGS = ["service", "startup", "product", "top-tier"] as const;

export const ItemSchema = z
  .object({
    id: z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*-\d{4}$/, "id must look like <topic-slug>-0001"),
    subtopic: z.string().min(2).max(60),
    difficulty: z.number().int().min(1).max(4),
    /** true = one of the most-asked / most important questions on this topic */
    important: z.boolean(),
    prompt: z.string().min(12).max(1800),
    /** exactly four options; the FIRST is the correct one (the seed shuffles them per id) */
    options: z.array(z.string().min(1).max(320)).length(4),
    concept: z.string().min(20).max(500),
    why: z.string().min(30).max(900),
    mistakes: z.array(z.string().min(5).max(240)).max(3).optional(),
    tip: z.string().max(300).optional(),
    follow: z.array(z.string().min(5).max(240)).max(2).optional(),
    companies: z.array(z.enum(STYLE_TAGS)).max(4).optional(),
  })
  .strict();
export type Item = z.infer<typeof ItemSchema>;

export const LessonSectionSchema = z
  .object({
    subtopic: z.string().min(2).max(60),
    summary: z.string().min(10).max(200),
    /** explanation, light markdown: paragraphs, "- " bullets, "1. " lists, **bold**, `code`, ``` fences, "### " headings */
    body: z.string().min(500).max(5000),
    key_points: z.array(z.string().min(5).max(300)).min(3).max(8),
    example: z.string().min(20).max(2500).optional(),
    mistakes: z.array(z.string().min(5).max(300)).min(2).max(6),
    interview_tips: z.array(z.string().min(5).max(300)).max(4).optional(),
  })
  .strict();

export const LessonSchema = z
  .object({
    topic: z.string(),
    title: z.string().min(2).max(80),
    summary: z.string().min(40).max(500),
    sections: z.array(LessonSectionSchema).min(6).max(18),
  })
  .strict();
export type Lesson = z.infer<typeof LessonSchema>;
