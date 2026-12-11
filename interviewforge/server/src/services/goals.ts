import { one, q } from "../db";
import { decrypt } from "../lib/crypto";
import { forbidden, notFound } from "../lib/http";
import { COMPANY_PROFILES, roundsFor, type CompanyType, type Experience, type RoundKey } from "../domain/catalog";
import type { ResumeProfile } from "../ai/tasks";

export interface GoalRow {
  id: string;
  user_id: string;
  mode: "role" | "jd";
  role_key: string;
  experience: Experience;
  daily_hours: number;
  company_type: CompanyType;
  company_name: string | null;
  exam_date: string | null;
  jd_id: string | null;
  resume_enc: string | null;
  resume_profile: ResumeProfile | null;
  placed_level: number | null;
  diagnostic: any;
  is_active: boolean;
  created_at: string;
}

export async function loadGoal(goalId: string, userId: string): Promise<GoalRow> {
  const g = await one<GoalRow>(`SELECT *, to_char(exam_date, 'YYYY-MM-DD') AS exam_date FROM goals WHERE id = $1`, [goalId]);
  if (!g) throw notFound("Goal not found");
  if (g.user_id !== userId) throw forbidden();
  return g;
}

export async function activeGoal(userId: string): Promise<GoalRow | null> {
  return one<GoalRow>(
    `SELECT *, to_char(exam_date, 'YYYY-MM-DD') AS exam_date FROM goals WHERE user_id = $1 ORDER BY is_active DESC, created_at DESC LIMIT 1`,
    [userId],
  );
}

export const goalRounds = (g: GoalRow): RoundKey[] => roundsFor(g.role_key, g.experience);

export interface JDContext {
  company: string;
  title: string;
  text: string;
  topicImportance: Record<string, number>;
  extraTopics: string[];
  styleNotes: string;
}

export async function jdContext(g: GoalRow): Promise<JDContext | null> {
  if (!g.jd_id) return null;
  const jd = await one<{ company: string; title: string; raw_text_enc: string; extracted: any }>(
    `SELECT company, title, raw_text_enc, extracted FROM job_descriptions WHERE id = $1`,
    [g.jd_id],
  );
  if (!jd) return null;
  return {
    company: jd.company,
    title: jd.title,
    text: decrypt(jd.raw_text_enc),
    topicImportance: jd.extracted?.topic_importance ?? {},
    extraTopics: jd.extracted?.extra_topics ?? [],
    styleNotes: jd.extracted?.company_style_notes ?? "",
  };
}

export function resumeText(g: GoalRow): string {
  try {
    return decrypt(g.resume_enc);
  } catch {
    return "";
  }
}

export function companyStyle(g: GoalRow, jd: JDContext | null): string {
  const base = COMPANY_PROFILES[g.company_type].style;
  const name = jd?.company || g.company_name;
  return [name ? `Target company: ${name}.` : "", base, jd?.styleNotes ?? ""].filter(Boolean).join(" ");
}

export const companyTags = (g: GoalRow, jd: JDContext | null) =>
  [g.company_type, jd?.company, g.company_name].filter((x): x is string => Boolean(x));

/** Interviewer notes from earlier rounds of this goal: technical notes flow into managerial and HR rounds. */
export async function carriedNotes(goalId: string, forRound: RoundKey): Promise<string> {
  const order: RoundKey[] = ["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr"];
  const before = order.slice(0, Math.max(0, order.indexOf(forRound)));
  if (!before.length) return "";
  const rows = await q<{ round_key: string; notes: any }>(
    `SELECT DISTINCT ON (round_key) round_key, notes FROM round_notes WHERE goal_id = $1 AND round_key = ANY($2) ORDER BY round_key, created_at DESC`,
    [goalId, before],
  );
  return rows
    .map((r) => {
      const n = r.notes ?? {};
      return `[${r.round_key}] weak: ${(n.weak_areas ?? []).join("; ") || "none noted"} | strengths: ${(n.strengths ?? []).join("; ") || "-"} | note: ${n.note_for_next_interviewer ?? ""}`;
    })
    .join("\n");
}
