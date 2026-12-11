import { q, tx } from "../db";
import { buildPlan, replan, type PlanDay, type PlanTask } from "../domain/plan";
import { goalRounds, jdContext, type GoalRow } from "./goals";
import type { RoundKey } from "../domain/catalog";

const todayISO = () => new Date().toISOString().slice(0, 10);

async function save(goalId: string, days: PlanDay[]) {
  await tx(async (c) => {
    await c.query(`DELETE FROM plan_days WHERE goal_id = $1`, [goalId]);
    for (const d of days) {
      await c.query(`INSERT INTO plan_days (goal_id, day_index, date, tasks, status) VALUES ($1,$2,$3,$4,$5)`, [goalId, d.day_index, d.date, JSON.stringify(d.tasks), d.status]);
    }
  });
}

export async function createPlan(g: GoalRow) {
  const jd = await jdContext(g);
  const res = buildPlan({
    roleKey: g.role_key,
    rounds: goalRounds(g),
    dailyHours: g.daily_hours,
    placedLevel: g.placed_level ?? 1,
    companyType: g.company_type,
    startDate: todayISO(),
    examDate: g.exam_date,
    topicImportance: jd?.topicImportance && Object.keys(jd.topicImportance).length ? jd.topicImportance : undefined,
    extraTopics: jd?.extraTopics,
  });
  await save(g.id, res.days);
  return res;
}

async function load(goalId: string): Promise<PlanDay[]> {
  return q<PlanDay>(`SELECT day_index, to_char(date,'YYYY-MM-DD') AS date, tasks, status FROM plan_days WHERE goal_id = $1 ORDER BY day_index`, [goalId]);
}

/** Load the plan, automatically re-planning if past days have unfinished tasks. */
export async function getPlan(g: GoalRow) {
  let days = await load(g.id);
  let replanned = { changed: false, missedDays: 0 };
  if (days.length) {
    const r = replan(days, todayISO(), g.daily_hours * 60, g.exam_date);
    if (r.changed) {
      await save(g.id, r.days);
      days = r.days;
    }
    replanned = { changed: r.changed, missedDays: r.missedDays };
  }
  const today = days.find((d) => d.date === todayISO()) ?? null;
  return { days, today, replanned, dailyMinutes: g.daily_hours * 60, examDate: g.exam_date };
}

export async function setTaskDone(goalId: string, dayIndex: number, taskId: string, done: boolean) {
  const days = await load(goalId);
  const d = days.find((x) => x.day_index === dayIndex);
  if (!d) return null;
  d.tasks = d.tasks.map((t) => (t.id === taskId ? { ...t, done } : t));
  const allDone = d.tasks.every((t) => t.done);
  await q(`UPDATE plan_days SET tasks = $3, status = $4 WHERE goal_id = $1 AND day_index = $2`, [
    goalId,
    dayIndex,
    JSON.stringify(d.tasks),
    allDone ? "done" : d.status === "done" ? "planned" : d.status,
  ]);
  return d;
}

/** Tick off the earliest open task that matches (e.g. after a round attempt or a practice session). */
export async function completeMatching(goalId: string, match: (t: PlanTask) => boolean, limit = 1) {
  const days = await load(goalId);
  let left = limit;
  for (const d of days) {
    let touched = false;
    d.tasks = d.tasks.map((t) => {
      if (left > 0 && !t.done && match(t)) {
        left--;
        touched = true;
        return { ...t, done: true };
      }
      return t;
    });
    if (touched) {
      await q(`UPDATE plan_days SET tasks = $3, status = $4 WHERE goal_id = $1 AND day_index = $2`, [
        goalId,
        d.day_index,
        JSON.stringify(d.tasks),
        d.tasks.every((t) => t.done) ? "done" : d.status,
      ]);
    }
    if (left <= 0) break;
  }
}

/** After a failed round: add targeted revision tasks to today's plan (a retake follows on the next day's list). */
export async function addRevisionTasks(goalId: string, round: RoundKey, level: number, topics: string[]) {
  if (!topics.length) return;
  const days = await load(goalId);
  const today = todayISO();
  let d = days.find((x) => x.date === today);
  const stamp = Date.now().toString(36);
  const revision: PlanTask[] = topics.slice(0, 4).map((t, i) => ({
    id: `rev${stamp}${i}`,
    type: "revision",
    title: `Revise ${t} (targeted from your last attempt)`,
    minutes: 25,
    topic: t,
    round_key: round,
    level,
    done: false,
  }));
  if (!d) {
    const idx = (days.at(-1)?.day_index ?? -1) + 1;
    d = { day_index: idx, date: today, tasks: [], status: "planned" };
    await q(`INSERT INTO plan_days (goal_id, day_index, date, tasks, status) VALUES ($1,$2,$3,'[]','planned') ON CONFLICT DO NOTHING`, [goalId, idx, today]);
  }
  d.tasks = [...revision, ...d.tasks];
  await q(`UPDATE plan_days SET tasks = $3 WHERE goal_id = $1 AND day_index = $2`, [goalId, d.day_index, JSON.stringify(d.tasks)]);
}
