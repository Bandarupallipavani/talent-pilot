import { one, q } from "../db";
import { COMPANY_PROFILES, LEVELS, ROUNDS, topicsFor, type CompanyType } from "../domain/catalog";
import { readiness, roadmap, type ProgressRow } from "../domain/progress";
import { goalRounds, jdContext, type GoalRow } from "./goals";
import { masteryMap } from "./mastery";
import { getPlan } from "./plan";
import { config } from "../config";
import { userTokensUsedToday } from "../ai/client";

export async function progressRowsFor(goalId: string) {
  return q<ProgressRow>(`SELECT level, round_key, best_score::float AS best_score, last_score::float AS last_score, attempts, passed FROM round_progress WHERE goal_id=$1`, [goalId]);
}

function streaks(days: string[]) {
  const set = new Set(days);
  const iso = (d: Date) => d.toISOString().slice(0, 10);
  let current = 0;
  const d = new Date();
  if (!set.has(iso(d))) d.setUTCDate(d.getUTCDate() - 1); // today not studied yet doesn't break the streak
  while (set.has(iso(d))) {
    current++;
    d.setUTCDate(d.getUTCDate() - 1);
  }
  const sorted = [...set].sort();
  let longest = 0;
  let run = 0;
  let prev: string | null = null;
  for (const s of sorted) {
    run = prev && (Date.parse(s) - Date.parse(prev)) / 86_400_000 === 1 ? run + 1 : 1;
    longest = Math.max(longest, run);
    prev = s;
  }
  return { current, longest };
}

export async function dashboard(g: GoalRow) {
  const rounds = goalRounds(g);
  const rows = await progressRowsFor(g.id);
  const map = roadmap(rounds, g.placed_level, rows, g.company_type);
  const mastery = await masteryMap(g.id);
  const jd = await jdContext(g);

  const heatmap = rounds
    .filter((r) => r !== "final_mock")
    .map((r) => {
      let topics = topicsFor(g.role_key, r);
      if (r === "technical_interview" && jd?.extraTopics.length) topics = [...topics, ...jd.extraTopics];
      return {
        round_key: r,
        label: ROUNDS[r].short,
        topics: topics.map((t) => {
          const m = mastery.get(t);
          return { topic: t, strength: m ? Math.round(m.strength * 100) : null, attempts: m?.attempts ?? 0, due: m ? m.due_at.getTime() <= Date.now() : false, importance: jd?.topicImportance[t] ?? null };
        }),
      };
    });

  const log = await q<{ day: string; seconds: number; questions: number }>(
    `SELECT to_char(day,'YYYY-MM-DD') AS day, seconds, questions FROM study_log WHERE user_id = $1 AND day >= current_date - 59 ORDER BY day`,
    [g.user_id],
  );
  const allDays = await q<{ day: string }>(`SELECT to_char(day,'YYYY-MM-DD') AS day FROM study_log WHERE user_id=$1 AND (seconds > 0 OR questions > 0)`, [g.user_id]);
  const last14 = Array.from({ length: 14 }, (_, i) => {
    const d = new Date();
    d.setUTCDate(d.getUTCDate() - (13 - i));
    const day = d.toISOString().slice(0, 10);
    const r = log.find((x) => x.day === day);
    return { day, minutes: Math.round((r?.seconds ?? 0) / 60), questions: r?.questions ?? 0 };
  });

  const readinessAll = (Object.keys(COMPANY_PROFILES) as CompanyType[]).map((c) => ({ company_type: c, label: COMPANY_PROFILES[c].label, ...readiness(rounds, rows, c) }));

  let jdReadiness = null;
  if (jd) {
    const imp = Object.entries(jd.topicImportance);
    const skillCov = imp.length ? imp.reduce((a, [t, w]) => a + w * (mastery.get(t)?.strength ?? 0), 0) / imp.reduce((a, [, w]) => a + w, 0) : 0;
    const roundsR = readiness(rounds, rows, g.company_type).score;
    jdReadiness = { company: jd.company, title: jd.title, score: Math.round(0.6 * roundsR + 40 * skillCov), rounds_component: roundsR, skills_component: Math.round(skillCov * 100) };
  }

  const recent = await q(
    `SELECT id, kind, round_key, level, status, score::float, verdict, started_at, ended_at FROM sessions WHERE goal_id=$1 ORDER BY started_at DESC LIMIT 8`,
    [g.id],
  );
  const active = await one(`SELECT id, kind, round_key, level, started_at FROM sessions WHERE goal_id=$1 AND status='active' ORDER BY started_at DESC LIMIT 1`, [g.id]);
  const plan = await getPlan(g);

  return {
    goal_id: g.id,
    placed_level: g.placed_level,
    placed_label: g.placed_level ? LEVELS[g.placed_level - 1].label : null,
    roadmap: map,
    heatmap,
    study: { last14, daily_goal_minutes: g.daily_hours * 60, streak: streaks(allDays.map((d) => d.day)), today_minutes: last14.at(-1)?.minutes ?? 0 },
    readiness: readinessAll,
    target_readiness: readinessAll.find((r) => r.company_type === g.company_type),
    jd_readiness: jdReadiness,
    recent_sessions: recent,
    active_session: active,
    today: plan.today,
    replanned: plan.replanned,
    limits: {
      questions_per_day: config.limits.dailyQuestions,
      questions_today: last14.at(-1)?.questions ?? 0,
      ai_tokens_per_day: config.limits.dailyAiTokens,
      ai_tokens_today: await userTokensUsedToday(g.user_id),
    },
  };
}
