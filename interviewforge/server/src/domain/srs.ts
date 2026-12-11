/**
 * Topic-level spaced repetition (SM-2 inspired).
 * Each answer updates a topic's strength estimate and next due date; weak or overdue topics are
 * picked more often when choosing the next question.
 */

export interface Mastery {
  topic: string;
  strength: number; // 0..1
  ease: number; // 1.3..3
  interval_days: number;
  due_at: Date;
  attempts: number;
  correct: number;
}

export function freshMastery(topic: string, now = new Date()): Mastery {
  return { topic, strength: 0.5, ease: 2.3, interval_days: 0, due_at: now, attempts: 0, correct: 0 };
}

/** score: 0..1 quality of the answer */
export function review(m: Mastery, score: number, now = new Date()): Mastery {
  const s = Math.max(0, Math.min(1, score));
  const alpha = m.attempts < 3 ? 0.5 : 0.3; // learn fast early, stabilise later
  const strength = m.strength * (1 - alpha) + s * alpha;
  let { ease, interval_days } = m;
  if (s >= 0.7) {
    interval_days = interval_days < 1 ? 1 : interval_days < 3 ? 3 : Math.min(60, interval_days * ease);
    ease = Math.min(3, ease + 0.1 * (s - 0.7) * 3);
  } else {
    interval_days = s >= 0.4 ? 0.5 : 0.2; // resurface within hours
    ease = Math.max(1.3, ease - (s < 0.4 ? 0.25 : 0.12));
  }
  return {
    ...m,
    strength,
    ease,
    interval_days,
    due_at: new Date(now.getTime() + interval_days * 86_400_000),
    attempts: m.attempts + 1,
    correct: m.correct + (s >= 0.7 ? 1 : 0),
  };
}

/** Weight for choosing a topic next: weaker, overdue, unseen and JD-important topics come up more. */
export function topicWeight(m: Mastery | undefined, importance = 1, now = new Date()): number {
  if (!m || m.attempts === 0) return 1.6 * importance; // cover unseen topics early
  const weakness = Math.pow(1.15 - m.strength, 2) * 3; // 0.02 .. 3.97
  const overdue = m.due_at.getTime() <= now.getTime() ? 1.5 : 0.6;
  return (0.15 + weakness) * overdue * importance;
}

export function weightedPick<T>(items: T[], weights: number[], rand = Math.random): T {
  const total = weights.reduce((a, b) => a + b, 0);
  let r = rand() * total;
  for (let i = 0; i < items.length; i++) {
    r -= weights[i];
    if (r <= 0) return items[i];
  }
  return items[items.length - 1];
}

/** Pick the next topic, avoiding immediate repetition of the last two topics when there is a choice. */
export function chooseTopic(
  topics: string[],
  mastery: Map<string, Mastery>,
  recent: string[],
  importance: Record<string, number> = {},
  rand = Math.random,
  now = new Date(),
): string {
  const pool = topics.length > 2 ? topics.filter((t) => !recent.slice(-2).includes(t)) : topics;
  return weightedPick(
    pool,
    pool.map((t) => topicWeight(mastery.get(t), importance[t] ?? 1, now)),
    rand,
  );
}
