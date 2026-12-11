import { q } from "../db";
import { SUBJECTS } from "../domain/catalog";
import { MCQ_TOPICS, topicSlug, type Lesson } from "../content/format";
import { lessons } from "../content/load";

/** A subtopic is weak after at least this many answers averaging under WEAK_SCORE. */
export const WEAK_MIN_ANSWERS = 2;
export const WEAK_SCORE = 0.6;
/** How far back answers count. */
const WINDOW_DAYS = 120;

export interface SubtopicStat {
  topic: string;
  slug: string;
  subtopic: string;
  /** the lesson section that teaches it, when one matches */
  section: string | null;
  answers: number;
  accuracy: number;
}

const sectionKey = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

/** Match a question's subtopic to a lesson section: exact, case-insensitive, or one name containing the other. */
export function matchSection(lesson: Lesson | undefined, subtopic: string): string | null {
  if (!lesson || !subtopic) return null;
  const k = sectionKey(subtopic);
  const secs = lesson.sections.map((s) => ({ name: s.subtopic, k: sectionKey(s.subtopic) }));
  return (
    secs.find((s) => s.name === subtopic)?.name ??
    secs.find((s) => s.k === k)?.name ??
    secs.find((s) => k.length >= 4 && (s.k.includes(k) || k.includes(s.k)))?.name ??
    null
  );
}

export const subjectForTopic = (topic: string) => Object.values(SUBJECTS).find((s) => s.topics.includes(topic)) ?? null;

/** The user's accuracy per topic/subtopic across every session kind, from graded answers. */
export async function subtopicStats(userId: string): Promise<SubtopicStat[]> {
  const rows = await q<{ topic: string; subtopic: string; n: string; acc: number }>(
    `SELECT qq.topic, qq.subtopic, count(*) n, avg(t.score)::float acc
       FROM session_turns t
       JOIN sessions s ON s.id = t.session_id
       JOIN questions qq ON qq.id = t.question_id
      WHERE s.user_id = $1 AND t.score IS NOT NULL AND t.answered_at > now() - make_interval(days => $2)
      GROUP BY 1, 2`,
    [userId, WINDOW_DAYS],
  );
  const ls = lessons();
  return rows.map((r) => {
    const slug = topicSlug(r.topic);
    return { topic: r.topic, slug, subtopic: r.subtopic, section: matchSection(ls.get(slug), r.subtopic), answers: Number(r.n), accuracy: r.acc };
  });
}

export async function learnIndex(userId: string) {
  const ls = lessons();
  const stats = await subtopicStats(userId);
  const mastery = await q<{ topic: string; strength: number; attempts: number }>(
    `SELECT m.topic, avg(m.strength)::float strength, sum(m.attempts)::int attempts
       FROM topic_mastery m JOIN goals g ON g.id = m.goal_id
      WHERE m.user_id = $1 AND g.is_active GROUP BY m.topic`,
    [userId],
  );
  const byTopic = new Map<string, { answers: number; correct: number }>();
  for (const s of stats) {
    const t = byTopic.get(s.topic) ?? { answers: 0, correct: 0 };
    t.answers += s.answers;
    t.correct += s.accuracy * s.answers;
    byTopic.set(s.topic, t);
  }
  const masteryOf = new Map(mastery.map((m) => [m.topic, m]));

  const weakSubtopics = stats
    .filter((s) => s.answers >= WEAK_MIN_ANSWERS && s.accuracy < WEAK_SCORE && ls.has(s.slug))
    .sort((a, b) => a.accuracy - b.accuracy || b.answers - a.answers)
    .slice(0, 12);

  const topics = MCQ_TOPICS.filter((t) => ls.has(t.slug)).map((t) => {
    const lesson = ls.get(t.slug)!;
    const agg = byTopic.get(t.topic);
    const m = masteryOf.get(t.topic);
    const accuracy = agg && agg.answers ? agg.correct / agg.answers : null;
    const weak = (agg !== undefined && agg.answers >= 4 && accuracy! < WEAK_SCORE) || (m !== undefined && m.attempts >= 3 && m.strength < 0.5) || weakSubtopics.some((w) => w.topic === t.topic);
    const subj = subjectForTopic(t.topic);
    return {
      slug: t.slug,
      topic: t.topic,
      title: lesson.title,
      summary: lesson.summary,
      round: t.round,
      group: subj?.group ?? (t.round === "aptitude" ? "Aptitude" : "Other"),
      subject: subj ? { key: subj.key, label: subj.label } : null,
      sections: lesson.sections.map((s) => s.subtopic),
      answers: agg?.answers ?? 0,
      accuracy,
      weak,
    };
  });
  return { topics, weak_subtopics: weakSubtopics, thresholds: { min_answers: WEAK_MIN_ANSWERS, score: WEAK_SCORE } };
}

export async function lessonFor(userId: string, slug: string) {
  const lesson = lessons().get(slug);
  const meta = MCQ_TOPICS.find((t) => t.slug === slug);
  if (!lesson || !meta) return null;
  const stats = (await subtopicStats(userId)).filter((s) => s.slug === slug);
  const sections = lesson.sections.map((sec) => {
    const mine = stats.filter((s) => s.section === sec.subtopic);
    const answers = mine.reduce((n, s) => n + s.answers, 0);
    const accuracy = answers ? mine.reduce((n, s) => n + s.accuracy * s.answers, 0) / answers : null;
    return { ...sec, answers, accuracy, weak: answers >= WEAK_MIN_ANSWERS && accuracy! < WEAK_SCORE };
  });
  const subj = subjectForTopic(meta.topic);
  return {
    slug,
    topic: meta.topic,
    title: lesson.title,
    summary: lesson.summary,
    subject: subj ? { key: subj.key, label: subj.label } : null,
    sections,
  };
}

/** Lesson links for the questions a student missed in a session (subject tests and rounds). */
export function learnLinks(missed: { topic: string; subtopic: string | null }[]) {
  const ls = lessons();
  const out = new Map<string, { slug: string; topic: string; section: string | null; missed: number }>();
  for (const m of missed) {
    const slug = topicSlug(m.topic);
    if (!ls.has(slug)) continue;
    const section = matchSection(ls.get(slug), m.subtopic ?? "");
    const key = `${slug}|${section ?? ""}`;
    const cur = out.get(key) ?? { slug, topic: m.topic, section, missed: 0 };
    cur.missed++;
    out.set(key, cur);
  }
  return [...out.values()].sort((a, b) => b.missed - a.missed).slice(0, 8);
}
