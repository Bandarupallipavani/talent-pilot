import { tryAI } from "../ai/client";
import { extractJD, extractResume, type JDExtract, type ResumeProfile } from "../ai/tasks";
import { ALL_TOPICS, ROLES, type Experience } from "../domain/catalog";
import { canonicalSkill, detectSkills, topicsForSkill } from "./skills";
import { q } from "../db";

export interface JDAnalysis extends JDExtract {
  source: "ai" | "rules";
  topic_importance: Record<string, number>;
  extra_topics: string[];
  injection_lines_removed: number;
}

const allCatalogTopics = () => new Set(Object.values(ALL_TOPICS).flat());

/** The role whose technical topics best cover what the JD asks for (weighted by importance). */
export function inferRole(topicImportance: Record<string, number>, title = ""): string {
  let best = "fullstack";
  let bestScore = 0;
  for (const role of Object.values(ROLES)) {
    const topics = new Set([...(role.topics.technical_mcq ?? []), ...(role.topics.technical_interview ?? [])]);
    let score = 0;
    for (const [t, w] of Object.entries(topicImportance)) if (topics.has(t)) score += w;
    score /= Math.sqrt(topics.size); // don't reward roles just for listing many topics
    if (new RegExp(`\\b${role.label.split(/[\s/(]/)[0]}\\b`, "i").test(title)) score *= 1.25;
    if (score > bestScore) [best, bestScore] = [role.key, score];
  }
  return best;
}

/** Rule-based extraction used when AI is unavailable. */
function ruleExtract(text: string): JDExtract {
  const skills = detectSkills(text);
  const max = skills[0]?.count ?? 1;
  const yrs = text.match(/(\d+)\s*(\+|-|to)?\s*(\d+)?\s*(years|yrs)/i);
  const min = yrs ? Number(yrs[1]) : 0;
  const experience_level: Experience = min >= 5 ? "5+" : min >= 3 ? "3-5" : min >= 1 ? "1-3" : "fresher";
  const title = text.split("\n").map((l) => l.trim()).find((l) => /(engineer|developer|sde|intern|architect)/i.test(l) && l.length < 90) ?? "Software Engineer";
  const bullets = text.split("\n").map((l) => l.replace(/^[\s•*\-–\d.)]+/, "").trim()).filter((l) => l.length > 25 && l.length < 220);
  return {
    role_title: title,
    experience_level,
    required_skills: skills.slice(0, 15).map((s) => ({ skill: s.skill, importance: Math.max(1, Math.min(5, Math.round(1 + (4 * s.count) / max))), category: "other" as const })),
    tools: skills.map((s) => s.skill),
    responsibilities: bullets.filter((b) => /^(build|design|develop|own|work|collaborate|write|maintain|implement|lead|improve|ensure)/i.test(b)).slice(0, 8),
    likely_rounds: ["Online assessment", "Technical interview", "HR"],
    company_style_notes: "",
    likely_questions: [],
    suspicious_instructions_found: false,
  };
}

export async function analyzeJD(userId: string, company: string, text: string, removedLines: number): Promise<JDAnalysis> {
  const ai = await tryAI(() => extractJD({ userId, company, text }));
  const base = ai ?? ruleExtract(text);
  const catalog = allCatalogTopics();
  const topic_importance: Record<string, number> = {};
  const unmapped: { skill: string; importance: number }[] = [];
  for (const s of base.required_skills) {
    const topics = topicsForSkill(s.skill).filter((t) => catalog.has(t));
    if (topics.length) for (const t of topics) topic_importance[t] = Math.max(topic_importance[t] ?? 1, s.importance);
    else if (s.category !== "soft_skill") unmapped.push(s);
  }
  // Behavioural rounds always matter a bit
  for (const t of ["Self Introduction", "Teamwork", "Motivation"]) topic_importance[t] = Math.max(topic_importance[t] ?? 0, 2);
  const extra_topics = unmapped
    .filter((s) => s.importance >= 3)
    .sort((a, b) => b.importance - a.importance)
    .slice(0, 4)
    .map((s) => canonicalSkill(s.skill));
  for (const t of extra_topics) topic_importance[t] = 4;

  if (!base.likely_questions.length) {
    const top = Object.entries(topic_importance).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([t]) => t);
    const rows = await q<{ prompt: string }>(
      `SELECT prompt FROM questions WHERE status='approved' AND topic = ANY($1) AND qtype IN ('short','design','behavioral')
        ORDER BY (companies @> ARRAY[$2]::text[]) DESC, difficulty DESC, random() LIMIT 10`,
      [top, company],
    );
    base.likely_questions = rows.map((r) => r.prompt);
  }
  return { ...base, source: ai ? "ai" : "rules", topic_importance, extra_topics, injection_lines_removed: removedLines };
}

export async function profileResume(userId: string, text: string): Promise<ResumeProfile & { source: "ai" | "rules" }> {
  const ai = await tryAI(() => extractResume({ userId, text }));
  if (ai) return { ...ai, source: "ai" };
  return { skills: detectSkills(text).map((s) => s.skill), projects: [], experience_summary: "", education: "", source: "rules" };
}

export function gapAnalysis(jd: JDAnalysis, resume: ResumeProfile | null) {
  const have = new Set((resume?.skills ?? []).map((s) => canonicalSkill(s).toLowerCase()));
  const req = jd.required_skills.map((s) => ({ ...s, canonical: canonicalSkill(s.skill) }));
  const matched = req.filter((s) => have.has(s.canonical.toLowerCase()));
  const missing = req.filter((s) => !have.has(s.canonical.toLowerCase())).sort((a, b) => b.importance - a.importance);
  return {
    has_resume: Boolean(resume),
    matched: matched.map((s) => ({ skill: s.canonical, importance: s.importance })),
    missing: missing.map((s) => ({ skill: s.canonical, importance: s.importance })),
    coverage: req.length ? Math.round((matched.reduce((a, s) => a + s.importance, 0) / req.reduce((a, s) => a + s.importance, 0)) * 100) : 0,
  };
}
