import { COMPANY_PROFILES, LEVELS, ROLES, ROUNDS, topicsFor, type CompanyType, type RoundKey } from "./catalog";

/**
 * Day-by-day study plan. Pure functions: buildPlan creates the initial schedule, replan reflows it
 * when days are missed (carrying unfinished tasks forward and compressing if there is an exam date).
 */

export type TaskType = "learn" | "practice" | "round" | "review" | "mock" | "revision";
export interface PlanTask {
  id: string;
  type: TaskType;
  title: string;
  minutes: number;
  topic?: string;
  round_key?: RoundKey;
  level?: number;
  done: boolean;
}
export interface PlanDay {
  day_index: number;
  date: string; // YYYY-MM-DD
  tasks: PlanTask[];
  status: "planned" | "done" | "partial" | "missed";
  /** tasks that were not finished on this day and were moved forward by re-planning */
  moved?: number;
}

export interface PlanInput {
  roleKey: string;
  rounds: RoundKey[];
  dailyHours: number;
  placedLevel: number;
  companyType: CompanyType;
  startDate: string;
  examDate?: string | null;
  /** JD mode: topic -> importance 1..5; low-importance topics get less time, unmapped ones are ignored */
  topicImportance?: Record<string, number>;
  /** extra JD topics not in the role catalog (e.g. "Kafka") practised in the technical interview round */
  extraTopics?: string[];
}

export interface PlanResult {
  days: PlanDay[];
  totalMinutes: number;
  dailyMinutes: number;
  warnings: string[];
}

export const addDays = (iso: string, n: number) => {
  const d = new Date(iso + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};
export const daysBetween = (a: string, b: string) => Math.round((Date.parse(b + "T00:00:00Z") - Date.parse(a + "T00:00:00Z")) / 86_400_000);

/** Ordered task backlog: per level, per round: learn+practice each topic, then the round attempt; a mock closes each level. */
export function buildBacklog(p: PlanInput): PlanTask[] {
  const role = ROLES[p.roleKey] ?? ROLES.fullstack;
  const target = Math.max(p.placedLevel, COMPANY_PROFILES[p.companyType].requiredLevel);
  const tasks: PlanTask[] = [];
  let n = 0;
  const id = () => `t${++n}`;
  const imp = p.topicImportance;

  for (let level = p.placedLevel; level <= target; level++) {
    const label = LEVELS[level - 1].label;
    const levelFactor = level === p.placedLevel ? 1 : 0.75; // later levels build on earlier study
    for (const round of p.rounds) {
      if (round === "final_mock") continue;
      let topics = topicsFor(p.roleKey, round);
      if (round === "technical_interview" && p.extraTopics?.length) topics = [...topics, ...p.extraTopics];
      if (imp) {
        topics = [...topics].sort((a, b) => (imp[b] ?? 1) - (imp[a] ?? 1));
      }
      for (const topic of topics) {
        const importance = imp ? imp[topic] ?? 1 : 3;
        const scale = imp ? 0.5 + importance / 5 : 1; // 0.7x .. 1.5x
        const learn = Math.round((role.studyMinutesPerTopic * levelFactor * scale) / 5) * 5;
        if (!(imp && importance <= 1 && level > p.placedLevel)) {
          tasks.push({ id: id(), type: "learn", title: `Study ${topic} (${label})`, minutes: Math.max(15, learn), topic, round_key: round, level, done: false });
        }
        tasks.push({ id: id(), type: "practice", title: `Practice ${topic} questions`, minutes: 20, topic, round_key: round, level, done: false });
      }
      tasks.push({
        id: id(),
        type: "round",
        title: `Attempt ${ROUNDS[round].label} — ${label}`,
        minutes: ROUNDS[round].timeLimitMin,
        round_key: round,
        level,
        done: false,
      });
    }
    if (p.rounds.includes("final_mock")) {
      tasks.push({ id: id(), type: "mock", title: `Final full mock — ${label}`, minutes: ROUNDS.final_mock.timeLimitMin, round_key: "final_mock", level, done: false });
    }
  }
  return tasks;
}

/** Pack tasks into days of `capacity` minutes, inserting a short spaced-review block every few days. */
export function pack(tasks: PlanTask[], startDate: string, capacity: number, startIndex = 0, idSeed = 10_000): PlanDay[] {
  const days: PlanDay[] = [];
  let cur: PlanTask[] = [];
  let used = 0;
  let seed = idSeed;
  const flush = () => {
    const i = days.length;
    days.push({ day_index: startIndex + i, date: addDays(startDate, i), tasks: cur, status: "planned" });
    cur = [];
    used = 0;
  };
  const reviewBlock = Math.min(20, Math.round(capacity * 0.15));
  let reviewPending = false;
  for (const t of tasks) {
    // a task larger than a whole day still gets its own day (e.g. a 150-minute mock on a 1-hour plan)
    if (used > 0 && used + t.minutes > capacity) flush();
    // every third day opens with a short spaced-review block (moved to the next day if a long task fills this one)
    if (cur.length === 0 && (days.length + 1) % 3 === 0) reviewPending = true;
    if (cur.length === 0 && reviewPending && reviewBlock >= 10 && reviewBlock + t.minutes <= capacity) {
      cur.push({ id: `r${seed++}`, type: "review", title: "Spaced review: your weakest topics", minutes: reviewBlock, done: false });
      used += reviewBlock;
      reviewPending = false;
    }
    cur.push(t);
    used += t.minutes;
    if (used >= capacity) flush();
  }
  if (cur.length) flush();
  return days;
}

export function buildPlan(p: PlanInput): PlanResult {
  const warnings: string[] = [];
  let backlog = buildBacklog(p);
  let capacity = p.dailyHours * 60;
  const totalMinutes = backlog.reduce((s, t) => s + t.minutes, 0);

  if (p.examDate) {
    const available = daysBetween(p.startDate, p.examDate);
    if (available < 1) warnings.push("Exam date is today or in the past — showing an open-ended plan.");
    else {
      const needed = Math.ceil(totalMinutes / capacity);
      if (needed > available) {
        // 1) trim study time on learn tasks (down to 60%), 2) then allow up to 25% longer days
        const ratio = Math.max(0.6, (available * capacity) / totalMinutes);
        backlog = backlog.map((t) => (t.type === "learn" ? { ...t, minutes: Math.max(15, Math.round((t.minutes * ratio) / 5) * 5) } : t));
        const trimmed = backlog.reduce((s, t) => s + t.minutes, 0);
        if (Math.ceil(trimmed / capacity) > available) {
          capacity = Math.min(Math.round(capacity * 1.25), Math.ceil(trimmed / available));
          warnings.push(`Plan is tight for your exam date: about ${Math.round(capacity / 6) / 10} h/day needed. Consider adding study time.`);
        }
        if (Math.ceil(trimmed / capacity) > available) warnings.push("Not everything fits before the exam date; the plan focuses on the most important topics first.");
      }
    }
  }

  return { days: pack(backlog, p.startDate, capacity), totalMinutes, dailyMinutes: capacity, warnings };
}

/**
 * Re-plan after missed days: past days keep their done tasks and are marked missed/partial/done;
 * every unfinished task (past or future) is reflowed from today, in original order.
 */
export function replan(days: PlanDay[], today: string, capacity: number, examDate?: string | null): { days: PlanDay[]; changed: boolean; missedDays: number } {
  const past = days.filter((d) => d.date < today);
  const hasStaleIncomplete = past.some((d) => d.tasks.some((t) => !t.done && t.type !== "review"));
  if (!hasStaleIncomplete) return { days, changed: false, missedDays: 0 };

  let missedDays = 0;
  // Past days keep only what was completed; unfinished tasks move forward (recorded in `moved`)
  // so a later replan never carries the same task twice.
  const kept: PlanDay[] = past.map((d) => {
    const done = d.tasks.filter((t) => t.done);
    const open = d.tasks.filter((t) => !t.done && t.type !== "review").length;
    const status: PlanDay["status"] = open === 0 ? (d.status === "missed" || d.status === "partial" ? d.status : "done") : done.length === 0 ? "missed" : "partial";
    if (status === "missed" && open > 0) missedDays++;
    return { ...d, tasks: done.map((t) => ({ ...t })), status, moved: (d.moved ?? 0) + open };
  });
  const remaining = days
    .flatMap((d) => d.tasks)
    .filter((t) => !t.done && t.type !== "review"); // review blocks are regenerated

  // keep today's already-completed tasks on today
  const todayDone = days.filter((d) => d.date >= today).flatMap((d) => d.tasks.filter((t) => t.done));
  let cap = capacity;
  if (examDate) {
    const avail = daysBetween(today, examDate);
    const need = remaining.reduce((s, t) => s + t.minutes, 0);
    if (avail > 0 && need / cap > avail) cap = Math.min(Math.round(capacity * 1.25), Math.ceil(need / avail));
  }
  const startIndex = (kept.at(-1)?.day_index ?? -1) + 1;
  const future = pack(remaining, today, cap, startIndex);
  if (todayDone.length) {
    if (future.length && future[0].date === today) future[0].tasks = [...todayDone, ...future[0].tasks];
    else future.unshift({ day_index: startIndex, date: today, tasks: todayDone, status: "planned" });
    future.forEach((d, i) => (d.day_index = startIndex + i));
  }
  return { days: [...kept, ...future], changed: true, missedDays };
}
