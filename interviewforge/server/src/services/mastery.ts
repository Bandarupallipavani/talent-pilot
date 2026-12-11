import { q } from "../db";
import { freshMastery, review, type Mastery } from "../domain/srs";

export async function masteryMap(goalId: string): Promise<Map<string, Mastery>> {
  const rows = await q<Mastery & { due_at: string }>(
    `SELECT topic, strength, ease, interval_days, due_at, attempts, correct FROM topic_mastery WHERE goal_id = $1`,
    [goalId],
  );
  return new Map(rows.map((r) => [r.topic, { ...r, due_at: new Date(r.due_at) }]));
}

export async function recordTopicResult(userId: string, goalId: string, topic: string, score: number) {
  const cur = (await masteryMap(goalId)).get(topic) ?? freshMastery(topic);
  const next = review(cur, score);
  await q(
    `INSERT INTO topic_mastery (user_id, goal_id, topic, strength, ease, interval_days, due_at, attempts, correct, updated_at)
     VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9, now())
     ON CONFLICT (goal_id, topic) DO UPDATE SET strength=$4, ease=$5, interval_days=$6, due_at=$7, attempts=$8, correct=$9, updated_at=now()`,
    [userId, goalId, topic, next.strength, next.ease, next.interval_days, next.due_at, next.attempts, next.correct],
  );
}

export async function logActivity(userId: string, goalId: string, seconds: number, questions: number) {
  await q(
    `INSERT INTO study_log (user_id, goal_id, day, seconds, questions) VALUES ($1,$2,current_date,$3,$4)
     ON CONFLICT (user_id, day) DO UPDATE SET seconds = study_log.seconds + $3, questions = study_log.questions + $4, goal_id = $2`,
    [userId, goalId, Math.max(0, Math.round(seconds)), questions],
  );
  await q(`UPDATE users SET last_active_at = now() WHERE id = $1`, [userId]);
}

export async function questionsToday(userId: string): Promise<number> {
  const r = await q<{ questions: number }>(`SELECT questions FROM study_log WHERE user_id = $1 AND day = current_date`, [userId]);
  return r[0]?.questions ?? 0;
}
