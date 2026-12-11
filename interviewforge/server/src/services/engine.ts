import { one, q } from "../db";
import { HttpError, bad, forbidden, notFound } from "../lib/http";
import { config } from "../config";
import {
  COMPANY_PROFILES,
  LEVELS,
  ROLES,
  ROUNDS,
  SUBJECTS,
  passMarkFor,
  topicsFor,
  type QType,
  type RoundDef,
  type RoundKey,
} from "../domain/catalog";
import { chooseTopic } from "../domain/srs";
import {
  CODING_CROSS_QUESTIONS,
  clamp10,
  explanationOf,
  gradeCode,
  gradeMCQ,
  gradeTextHeuristic,
  overallFor,
  verdictFrom,
  type Confidence,
  type Evaluation,
} from "../domain/grading";
import { isUnlocked, roadmap, type ProgressRow } from "../domain/progress";
import { countUnseen, getQuestion, markSeen, pickSeenForPractice, pickUnseen } from "../bank/questions";
import { generateAndStore } from "../bank/generator";
import { publicQuestion, type QuestionRow } from "../bank/schema";
import { runCode, type Lang, type TestCase } from "../runner/sandbox";
import { aiStatus, tryAI } from "../ai/client";
import { evaluateAnswer, hiringDecision, interviewerTurn, personalizedQuestion, roundNotes, type RoundNotes } from "../ai/tasks";
import { carriedNotes, companyStyle, companyTags, goalRounds, jdContext, loadGoal, resumeText, type GoalRow } from "./goals";
import { logActivity, masteryMap, questionsToday, recordTopicResult } from "./mastery";
import { learnLinks } from "./learn";
import { addRevisionTasks, completeMatching, createPlan } from "./plan";

// ------------------------------------------------------------------ types

export type SessionKind = "diagnostic" | "round" | "practice" | "final_mock" | "subject";
/** Pass mark for stand-alone subject tests (they don't gate anything, it only labels the result). */
export const SUBJECT_PASS_MARK = 70;

interface SubPlan {
  rounds: RoundKey[];
  counts: Record<string, number>;
  asked: Record<string, number>;
  index: number;
}
export interface SessionState {
  difficulty: number;
  mainAsked: number;
  questionCount: number;
  followUps: number;
  pendingFollowUp: string | null;
  /** rubric for a fallback follow-up (generic coding cross-questions) so it can be graded without AI */
  pendingFollowUpMeta?: { reference?: string; key_points?: string[] } | null;
  currentTurnId: string | null;
  lastMainTurnId: string | null;
  recentTopics: string[];
  askedPrompts: string[];
  personalAsked: Record<string, number>;
  sub?: SubPlan;
  diag?: { slots: { round: RoundKey; qtypes: QType[] }[] };
  exhausted?: boolean;
  /** subject-test key (kind = "subject") */
  subject?: string;
}
export interface SessionRow {
  id: string;
  user_id: string;
  goal_id: string;
  kind: SessionKind;
  round_key: RoundKey;
  level: number;
  assessed: boolean;
  status: "active" | "completed" | "abandoned" | "expired";
  subject_key: string | null;
  state: SessionState;
  time_limit_sec: number | null;
  started_at: string;
  ended_at: string | null;
  score: number | null;
  verdict: string | null;
  report: any;
  integrity: { tab_switches: number; paste_blocked: number };
}
interface TurnRow {
  id: string;
  session_id: string;
  idx: number;
  round_key: RoundKey;
  question_id: string | null;
  parent_turn_id: string | null;
  kind: "main" | "follow_up";
  topic: string;
  difficulty: number;
  prompt: string;
  answer: string | null;
  answer_meta: any;
  draft: string | null;
  meta: any;
  evaluation: Evaluation | null;
  score: number | null;
  asked_at: string;
  answered_at: string | null;
}

const DIAG_SLOTS: { round: RoundKey; qtypes: QType[] }[] = [
  ...Array(3).fill({ round: "aptitude", qtypes: ["mcq"] }),
  ...Array(7).fill({ round: "technical_mcq", qtypes: ["mcq"] }),
  ...Array(2).fill({ round: "technical_interview", qtypes: ["short"] }),
  { round: "hr", qtypes: ["behavioral"] },
];
const FINAL_MOCK_COUNTS: Record<string, number> = { aptitude: 5, technical_mcq: 6, coding: 1, system_design: 1, technical_interview: 3, managerial: 2, hr: 3 };
const EXPERIENCE_PRIOR: Record<string, number> = { fresher: 1.3, "1-3": 2, "3-5": 2.6, "5+": 3 };

const firstName = (n: string) => (n || "").trim().split(/\s+/)[0] || undefined;

// ------------------------------------------------------------------ helpers

async function loadSession(id: string, userId: string): Promise<SessionRow> {
  const s = await one<SessionRow>(`SELECT * FROM sessions WHERE id = $1`, [id]);
  if (!s) throw notFound("Session not found");
  if (s.user_id !== userId) throw forbidden();
  return s;
}
const turnsOf = (sessionId: string) => q<TurnRow>(`SELECT * FROM session_turns WHERE session_id = $1 ORDER BY idx`, [sessionId]);
const saveState = (s: SessionRow) => q(`UPDATE sessions SET state = $2 WHERE id = $1`, [s.id, JSON.stringify(s.state)]);

async function progressRows(goalId: string): Promise<ProgressRow[]> {
  return q<ProgressRow>(`SELECT level, round_key, best_score::float AS best_score, last_score::float AS last_score, attempts, passed FROM round_progress WHERE goal_id = $1`, [goalId]);
}

function currentRound(s: SessionRow): RoundKey {
  if (s.kind === "diagnostic") return s.state.diag!.slots[Math.min(s.state.mainAsked, s.state.diag!.slots.length - 1)].round;
  if (s.kind === "final_mock") return s.state.sub!.rounds[Math.min(s.state.sub!.index, s.state.sub!.rounds.length - 1)];
  return s.round_key;
}

function difficultyBand(s: SessionRow): [number, number] {
  if (s.kind === "diagnostic" || s.kind === "subject") return [1, 4];
  return [Math.max(1, s.level - 1), Math.min(4, s.level + (s.level >= 3 ? 1 : 0))];
}

export function deadline(s: SessionRow): number | null {
  return s.time_limit_sec ? new Date(s.started_at).getTime() + s.time_limit_sec * 1000 : null;
}

function publicTurn(t: TurnRow, q: QuestionRow | null, round: RoundDef) {
  return {
    id: t.id,
    idx: t.idx,
    kind: t.kind,
    round_key: t.round_key,
    persona: { name: round.persona.name, title: round.persona.title },
    topic: t.topic,
    difficulty: t.difficulty,
    level_label: LEVELS[t.difficulty - 1]?.label,
    intro: t.meta?.intro ?? null,
    prompt: t.prompt,
    question: q ? publicQuestion(q) : null,
    qtype: (q?.qtype ?? t.meta?.qtype ?? "short") as QType,
    personalized: t.meta?.personalized ?? null,
    draft: t.draft,
    answer: t.answer,
    answer_meta: t.answer_meta,
    evaluation: t.evaluation,
    asked_at: t.asked_at,
    answered_at: t.answered_at,
  };
}

export function publicSession(s: SessionRow) {
  return {
    id: s.id,
    goal_id: s.goal_id,
    kind: s.kind,
    round_key: s.round_key,
    subject: s.subject_key ? { key: s.subject_key, label: SUBJECTS[s.subject_key]?.label ?? s.subject_key } : null,
    current_round: s.status === "active" ? currentRound(s) : s.round_key,
    level: s.level,
    level_label: LEVELS[s.level - 1]?.label,
    assessed: s.assessed,
    status: s.status,
    started_at: s.started_at,
    deadline: deadline(s),
    progress: { asked: s.state.mainAsked, total: s.state.questionCount },
    score: s.score,
    verdict: s.verdict,
    report: s.report,
    integrity: s.integrity,
  };
}

// ------------------------------------------------------------------ create / resume

export async function startSession(user: { id: string; name: string }, body: { goalId: string; kind: SessionKind; roundKey?: RoundKey; level?: number; subjectKey?: string }) {
  const g = await loadGoal(body.goalId, user.id);
  const rounds = goalRounds(g);
  let round: RoundKey;
  let level: number;

  const subject = body.kind === "subject" ? SUBJECTS[body.subjectKey ?? ""] : null;
  if (body.kind === "subject" && !subject) throw bad("Unknown subject");
  if (body.kind === "diagnostic") {
    round = "technical_mcq";
    level = Math.round(EXPERIENCE_PRIOR[g.experience]);
  } else if (subject) {
    // Subject tests are open to everyone: no diagnostic or unlocking needed.
    round = subject.round;
    level = g.placed_level ?? Math.round(EXPERIENCE_PRIOR[g.experience]);
  } else {
    if (g.placed_level == null) throw bad("Take the 15-minute diagnostic first so we can place you at the right level.", "diagnostic_required");
    round = body.kind === "final_mock" ? "final_mock" : (body.roundKey as RoundKey);
    if (!round || !rounds.includes(round)) throw bad("This round isn't part of your track.");
    level = body.level ?? g.placed_level;
    const map = roadmap(rounds, g.placed_level, await progressRows(g.id), g.company_type);
    if (!isUnlocked(map, level, round)) throw new HttpError(403, "This round is locked. Pass the previous round first.", "locked");
  }

  // Resume where you left off: one active session per goal/kind/round/level.
  const existing = await one<SessionRow>(
    `SELECT * FROM sessions WHERE user_id=$1 AND goal_id=$2 AND kind=$3 AND round_key=$4 AND level=$5 AND subject_key IS NOT DISTINCT FROM $6 AND status='active' ORDER BY started_at DESC LIMIT 1`,
    [user.id, g.id, body.kind, round, level, subject?.key ?? null],
  );
  if (existing) {
    const state = await sessionView(existing.id, user.id);
    if (state.session.status === "active") return { ...state, resumed: true };
  }

  const def = ROUNDS[round];
  const state: SessionState = {
    difficulty: level,
    mainAsked: 0,
    questionCount: def.questionCount,
    followUps: 0,
    pendingFollowUp: null,
    currentTurnId: null,
    lastMainTurnId: null,
    recentTopics: [],
    askedPrompts: [],
    personalAsked: {},
  };
  let timeLimit: number | null = def.timeLimitMin * 60;
  if (body.kind === "diagnostic") {
    state.diag = { slots: DIAG_SLOTS };
    state.questionCount = DIAG_SLOTS.length;
    state.difficulty = EXPERIENCE_PRIOR[g.experience];
    timeLimit = 15 * 60;
  }
  if (body.kind === "final_mock") {
    const subRounds = rounds.filter((r) => r !== "final_mock");
    state.sub = { rounds: subRounds, counts: Object.fromEntries(subRounds.map((r) => [r, FINAL_MOCK_COUNTS[r] ?? 2])), asked: {}, index: 0 };
    state.questionCount = subRounds.reduce((n, r) => n + (FINAL_MOCK_COUNTS[r] ?? 2), 0);
  }
  if (body.kind === "practice") timeLimit = null;
  if (subject) {
    state.subject = subject.key;
    state.questionCount = subject.count;
    state.difficulty = Math.min(3, level);
    timeLimit = subject.timeLimitMin * 60;
  }

  const s = (await one<SessionRow>(
    `INSERT INTO sessions (user_id, goal_id, kind, round_key, level, assessed, state, time_limit_sec, subject_key) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9) RETURNING *`,
    [user.id, g.id, body.kind, round, level, body.kind !== "practice", JSON.stringify(state), timeLimit, subject?.key ?? null],
  ))!;
  const turn = await nextTurn(s, g, user);
  if (!turn) {
    await q(`UPDATE sessions SET status='abandoned', ended_at=now() WHERE id=$1`, [s.id]);
    throw new HttpError(409, "No new questions are available for this round right now. Try another round or come back later.", "bank_exhausted");
  }
  return sessionView(s.id, user.id);
}

export async function sessionView(sessionId: string, userId: string) {
  let s = await loadSession(sessionId, userId);
  const dl = deadline(s);
  if (s.status === "active" && dl && Date.now() > dl + 30_000) {
    await finishSession(s, "expired");
    s = await loadSession(sessionId, userId);
  }
  const turns = await turnsOf(s.id);
  const out = [];
  for (const t of turns) {
    const qq = t.question_id ? await getQuestion(t.question_id) : null;
    out.push(publicTurn(t, qq, ROUNDS[t.round_key]));
  }
  return { session: publicSession(s), turns: out, current: out.find((t) => t.id === s.state.currentTurnId && !t.answered_at) ?? null };
}

// ------------------------------------------------------------------ question selection

interface Picked {
  question: QuestionRow | null;
  prompt: string;
  topic: string;
  difficulty: number;
  qtype: QType;
  meta: Record<string, unknown>;
}

async function pickForRound(s: SessionRow, g: GoalRow, user: { id: string; name: string }, round: RoundKey): Promise<Picked | null> {
  const def = ROUNDS[round];
  const st = s.state;
  const jd = await jdContext(g);
  const qtypes = s.kind === "diagnostic" ? st.diag!.slots[st.mainAsked].qtypes : def.qtypes;
  let topics = st.subject ? SUBJECTS[st.subject].topics : topicsFor(g.role_key, round);
  if (!st.subject && round === "technical_interview" && jd?.extraTopics?.length) topics = [...topics, ...jd.extraTopics];
  const importance = jd?.topicImportance ?? {};
  const [lo, hi] = difficultyBand(s);
  const target = Math.max(lo, Math.min(hi, Math.round(st.difficulty)));
  const tags = companyTags(g, jd);

  // 1) Personalised question from the resume (technical/managerial/HR) or the JD (technical) — needs AI.
  const roundAskedSoFar = s.kind === "final_mock" ? st.sub!.asked[round] ?? 0 : st.mainAsked;
  const conversationalText = ["technical_interview", "managerial", "hr"].includes(round) && s.kind !== "diagnostic";
  if (conversationalText && aiStatus().configured && (st.personalAsked[round] ?? 0) < 1 && roundAskedSoFar >= 1) {
    const resume = resumeText(g);
    const source: "jd" | "resume" | null = jd && round === "technical_interview" ? "jd" : resume ? "resume" : jd ? "jd" : null;
    if (source) {
      const notes = await carriedNotes(g.id, round);
      const ai = await tryAI(() =>
        personalizedQuestion({
          userId: user.id,
          persona: def.persona,
          round,
          difficulty: target,
          source,
          material: source === "jd" ? `Company: ${jd!.company}\nRole: ${jd!.title}\n\n${jd!.text}` : resume,
          notes,
          avoid: st.askedPrompts,
        }),
      );
      if (ai) {
        st.personalAsked[round] = (st.personalAsked[round] ?? 0) + 1;
        return {
          question: null,
          prompt: ai.question,
          topic: topics.includes(ai.topic) ? ai.topic : source === "jd" ? jd!.extraTopics[0] ?? topics[0] : "Projects",
          difficulty: target,
          qtype: round === "technical_interview" ? "short" : "behavioral",
          meta: { personalized: source, reference: ai.reference_answer, key_points: ai.key_points },
        };
      }
    }
  }

  // 2) Bank first: topic by spaced repetition, nearest difficulty, never seen by this user.
  const mastery = await masteryMap(g.id);
  const tried = new Set<string>();
  for (let attempt = 0; attempt < topics.length; attempt++) {
    const remaining = topics.filter((t) => !tried.has(t));
    if (!remaining.length) break;
    const topic = chooseTopic(remaining, mastery, st.recentTopics, importance);
    tried.add(topic);
    for (const d of [target, target - 1, target + 1, target - 2, target + 2].filter((d) => d >= 1 && d <= 4)) {
      const qq = await pickUnseen({ userId: user.id, roleKey: g.role_key, round, topic, difficulty: d, qtypes, companyTags: tags });
      if (qq) {
        // Top up the shared bank in the background before this slice runs dry.
        if (aiStatus().configured && (await countUnseen(user.id, round, topic, target)) < 3) {
          generateAndStore({ userId: null, roleKey: g.role_key, round, topic, difficulty: target, qtype: qtypes[0], companyStyle: COMPANY_PROFILES[g.company_type].style, company: jd?.company }).catch(
            (e) => console.warn("[gen] background top-up failed:", (e as Error).message),
          );
        }
        return { question: qq, prompt: qq.prompt, topic, difficulty: d, qtype: qq.qtype, meta: {} };
      }
    }
  }

  // 3) Bank exhausted for this round: generate (validated) questions now, then pick again.
  if (aiStatus().configured) {
    const topic = chooseTopic(topics, mastery, [], importance);
    const gen = await generateAndStore({
      userId: user.id,
      roleKey: g.role_key,
      round,
      topic,
      difficulty: target,
      qtype: qtypes[0],
      company: jd?.company,
      companyStyle: companyStyle(g, jd),
    }).catch(() => null);
    if (gen?.approved.length) {
      const qq = await pickUnseen({ userId: user.id, roleKey: g.role_key, round, topic, difficulty: target, qtypes, companyTags: tags });
      if (qq) return { question: qq, prompt: qq.prompt, topic, difficulty: target, qtype: qq.qtype, meta: { fresh: true } };
    }
  }
  // 4) Subject tests are practice: once every question has been seen, reuse the least-recently seen ones
  //     (never one already asked in this session) instead of stopping.
  if (st.subject) {
    const asked = (await q<{ question_id: string }>(`SELECT question_id FROM session_turns WHERE session_id=$1 AND question_id IS NOT NULL`, [s.id])).map((r) => r.question_id);
    const qq = await pickSeenForPractice({ userId: user.id, round, topics, qtypes, excludeIds: asked });
    if (qq) return { question: qq, prompt: qq.prompt, topic: qq.topic, difficulty: qq.difficulty, qtype: qq.qtype, meta: { repeat: true } };
  }
  return null;
}

async function nextTurn(s: SessionRow, g: GoalRow, user: { id: string; name: string }): Promise<TurnRow | null> {
  const st = s.state;
  const count = await one<{ n: string }>(`SELECT count(*) n FROM session_turns WHERE session_id=$1`, [s.id]);
  const idx = Number(count?.n ?? 0);

  // Follow-up / cross-question on the last main question
  if (st.pendingFollowUp && st.lastMainTurnId) {
    const parent = await one<TurnRow>(`SELECT * FROM session_turns WHERE id=$1`, [st.lastMainTurnId]);
    if (parent) {
      const t = (await one<TurnRow>(
        `INSERT INTO session_turns (session_id, idx, round_key, question_id, parent_turn_id, kind, topic, difficulty, prompt, meta)
         VALUES ($1,$2,$3,NULL,$4,'follow_up',$5,$6,$7,$8) RETURNING *`,
        [s.id, idx, parent.round_key, parent.id, parent.topic, parent.difficulty, st.pendingFollowUp, JSON.stringify({ qtype: parent.meta?.qtype === "code" || parent.round_key === "coding" ? "short" : parent.meta?.qtype ?? "short", ...(st.pendingFollowUpMeta ?? {}) })],
      ))!;
      st.followUps++;
      st.pendingFollowUp = null;
      st.pendingFollowUpMeta = null;
      st.currentTurnId = t.id;
      await saveState(s);
      return t;
    }
  }

  // Free-tier daily question cap (cost control)
  if ((await questionsToday(user.id)) >= config.limits.dailyQuestions) {
    throw new HttpError(429, `You've reached today's free limit of ${config.limits.dailyQuestions} questions. Your progress is saved — come back tomorrow!`, "daily_limit");
  }

  let round: RoundKey;
  let picked: Picked | null = null;
  for (;;) {
    if (s.kind === "final_mock") {
      const sub = st.sub!;
      while (sub.index < sub.rounds.length && (sub.asked[sub.rounds[sub.index]] ?? 0) >= sub.counts[sub.rounds[sub.index]]) sub.index++;
      if (sub.index >= sub.rounds.length) return null;
    } else if (st.mainAsked >= st.questionCount) return null;

    round = currentRound(s);
    picked = await pickForRound(s, g, user, round);
    if (picked) break;
    if (s.kind === "final_mock") {
      st.sub!.counts[round] = st.sub!.asked[round] ?? 0; // skip a dry sub-round
      continue;
    }
    if (s.kind === "diagnostic" && st.mainAsked < st.questionCount - 1) {
      st.mainAsked++; // skip an empty diagnostic slot
      continue;
    }
    st.exhausted = true;
    await saveState(s);
    return null;
  }
  const def = ROUNDS[round!];

  // Interviewer lead-in for conversational rounds (AI, with a template fallback)
  const roundIndex = s.kind === "final_mock" ? st.sub!.asked[round!] ?? 0 : st.mainAsked;
  let intro: string | null = null;
  if (def.conversational && s.kind !== "diagnostic") {
    const last = await one<TurnRow>(`SELECT prompt, answer FROM session_turns WHERE session_id=$1 AND answer IS NOT NULL ORDER BY idx DESC LIMIT 1`, [s.id]);
    const ai = aiStatus().configured
      ? await tryAI(() =>
          interviewerTurn({
            userId: user.id,
            persona: def.persona,
            round: round!,
            question: picked!.prompt,
            previousExchange: last && roundIndex > 0 ? `Interviewer: ${last.prompt}\nCandidate: ${String(last.answer).slice(0, 1500)}` : undefined,
            isFirst: roundIndex === 0,
            candidateName: firstName(user.name),
          }),
        )
      : null;
    intro = ai?.utterance ?? (roundIndex === 0 ? `Hi${firstName(user.name) ? " " + firstName(user.name) : ""}, I'm ${def.persona.name}, ${def.persona.title}. Let's start the ${def.label.toLowerCase()}.` : null);
  }

  const t = (await one<TurnRow>(
    `INSERT INTO session_turns (session_id, idx, round_key, question_id, kind, topic, difficulty, prompt, meta)
     VALUES ($1,$2,$3,$4,'main',$5,$6,$7,$8) RETURNING *`,
    [s.id, idx, round!, picked.question?.id ?? null, picked.topic, picked.difficulty, picked.prompt, JSON.stringify({ ...picked.meta, intro, qtype: picked.qtype })],
  ))!;
  if (picked.question) await markSeen(user.id, picked.question.id);
  st.mainAsked++;
  if (st.sub) st.sub.asked[round!] = (st.sub.asked[round!] ?? 0) + 1;
  st.followUps = 0;
  st.pendingFollowUp = null;
  st.currentTurnId = t.id;
  st.lastMainTurnId = t.id;
  st.recentTopics = [...st.recentTopics, picked.topic].slice(-4);
  st.askedPrompts = [...st.askedPrompts, picked.prompt.slice(0, 160)].slice(-30);
  await saveState(s);
  return t;
}

// ------------------------------------------------------------------ answering

export interface AnswerBody {
  turnId: string;
  answer?: string;
  choice?: number | null;
  confidence?: Confidence;
  language?: Lang;
  mode?: "text" | "voice";
  skipped?: boolean;
}

function fromAI(ai: Awaited<ReturnType<typeof evaluateAnswer>>, round: RoundDef, base?: Evaluation): Evaluation {
  const scores = { accuracy: clamp10(ai.accuracy), depth: clamp10(ai.depth), communication: clamp10(ai.communication), confidence: clamp10(ai.confidence) };
  const exp = base?.explanation;
  return {
    verdict: ai.verdict ?? verdictFrom(scores.accuracy),
    scores,
    overall: overallFor(scores, round),
    model_answer: ai.model_answer || base?.model_answer || "",
    explanation: {
      concept: ai.concept || exp?.concept || "",
      why: ai.why || exp?.why || "",
      common_mistakes: ai.common_mistakes?.length ? ai.common_mistakes : exp?.common_mistakes ?? [],
      edge_cases: ai.edge_cases?.length ? ai.edge_cases : exp?.edge_cases ?? [],
      brute_force: ai.brute_force || exp?.brute_force || "",
      optimal: ai.optimal || exp?.optimal || "",
      complexity: ai.complexity || exp?.complexity || "",
    },
    phrasing_tip: ai.phrasing_tip || base?.phrasing_tip || "",
    improvement: ai.improvement || base?.improvement || "",
    interviewer_reaction: ai.interviewer_reaction,
    follow_up: ai.follow_up?.trim() ? ai.follow_up.trim() : null,
    weak_signal: ai.weak_signal,
    source: "ai",
  };
}

export async function answerTurn(user: { id: string; name: string }, sessionId: string, body: AnswerBody) {
  const s = await loadSession(sessionId, user.id);
  if (s.status !== "active") throw bad("This session has ended.", "session_closed");
  const t = await one<TurnRow>(`SELECT * FROM session_turns WHERE id=$1 AND session_id=$2`, [body.turnId, s.id]);
  if (!t) throw notFound("Question not found in this session");
  if (t.answered_at) throw bad("Already answered.", "already_answered");
  if (s.state.currentTurnId !== t.id) throw bad("Please answer the current question.", "not_current");

  const g = await loadGoal(s.goal_id, user.id);
  const dl = deadline(s);
  const late = Boolean(dl && Date.now() > dl);
  const round = ROUNDS[t.round_key];
  const qq = t.question_id ? await getQuestion(t.question_id) : null;
  const parent = t.parent_turn_id ? await one<TurnRow>(`SELECT * FROM session_turns WHERE id=$1`, [t.parent_turn_id]) : null;
  const parentQ = parent?.question_id ? await getQuestion(parent.question_id) : null;
  const qtype: QType = qq?.qtype ?? t.meta?.qtype ?? "short";
  const answer = (body.skipped ? "" : body.answer ?? "").slice(0, 20_000);
  const jd = await jdContext(g);
  let ev: Evaluation;
  let runSummary: any = null;

  const wantFollowUp = round.conversational && s.kind !== "diagnostic" && !body.skipped && !late && s.state.followUps < (s.kind === "final_mock" ? 1 : round.maxFollowUps);

  if (qtype === "mcq" && qq) {
    ev = gradeMCQ(qq, body.skipped ? null : body.choice ?? null, body.confidence ?? "unsure", round);
  } else if (qtype === "code" && qq?.code_spec) {
    const lang: Lang = body.language === "javascript" ? "javascript" : "python";
    const fn = qq.code_spec.function_names?.[lang] ?? qq.code_spec.function_name;
    const run = answer.trim()
      ? await runCode({ language: lang, code: answer, functionName: fn, tests: qq.code_spec.tests as TestCase[] })
      : { ok: false, results: [], passed: 0, total: qq.code_spec.tests.length, stdout: "", compileError: "No code submitted" };
    runSummary = run;
    ev = gradeCode(qq, answer, run, round);
    if (answer.trim() && !run.infraError) {
      const ai = await tryAI(() =>
        evaluateAnswer({
          userId: user.id,
          persona: round.persona,
          round: t.round_key,
          qtype,
          topic: t.topic,
          difficulty: t.difficulty,
          question: t.prompt,
          isFollowUp: false,
          referenceAnswer: qq.correct_answer,
          answer: "```" + lang + "\n" + answer + "\n```",
          codeResults: `${run.passed}/${run.total} tests passed${run.compileError ? `; error: ${run.compileError}` : ""}${run.timedOut ? "; timed out" : ""}`,
          companyStyle: companyStyle(g, jd),
          allowFollowUp: wantFollowUp,
        }),
      );
      if (ai) {
        const merged = fromAI(ai, round, ev);
        merged.scores.accuracy = ev.scores.accuracy; // tests are authoritative for correctness
        merged.verdict = ev.verdict;
        merged.overall = overallFor(merged.scores, round);
        merged.tests = ev.tests;
        ev = merged;
      }
    }
  } else {
    const ai = answer.trim()
      ? await tryAI(async () =>
          evaluateAnswer({
            userId: user.id,
            persona: round.persona,
            round: t.round_key,
            qtype,
            topic: t.topic,
            difficulty: t.difficulty,
            question: t.prompt,
            isFollowUp: t.kind === "follow_up",
            referenceAnswer: qq?.correct_answer ?? t.meta?.reference ?? undefined,
            keyPoints: qq?.key_points?.length ? qq.key_points : t.meta?.key_points,
            answer,
            context:
              t.kind === "follow_up" && parent
                ? `Original question: ${parent.prompt}\nCandidate's original answer: ${String(parent.answer ?? "").slice(0, 3000)}`
                : t.round_key === "managerial" || t.round_key === "hr"
                  ? await carriedNotes(g.id, t.round_key)
                  : undefined,
            companyStyle: companyStyle(g, jd),
            allowFollowUp: wantFollowUp,
          }),
        )
      : null;
    const pseudo: QuestionRow | null =
      qq ?? (t.meta?.reference ? ({ qtype, topic: t.topic, correct_answer: t.meta.reference, key_points: t.meta.key_points ?? [], common_mistakes: [], follow_ups: [], explanation: {}, phrasing_tip: "" } as any) : null);
    const heuristic = gradeTextHeuristic(pseudo, answer, round, { prompt: t.prompt, isFollowUp: t.kind === "follow_up" });
    ev = ai ? fromAI(ai, round, heuristic) : heuristic;
    if (!ai && !pseudo && answer.trim()) {
      // No AI and no rubric (e.g. a follow-up from the bank): don't pretend to grade it.
      ev.ungraded = true;
      ev.verdict = "partial";
      ev.improvement = "AI feedback is unavailable right now, so this answer isn't scored. Compare it with the follow-up questions in the explanation and practise saying it out loud.";
    }
  }

  if (body.mode === "voice") {
    // voice answers: penalise heavy filler use slightly in communication
    const fillers = (answer.match(/\b(um+|uh+|erm)\b/gi) ?? []).length;
    if (fillers > 3) ev.scores.communication = clamp10(ev.scores.communication - Math.min(2, fillers * 0.2));
    ev.overall = overallFor(ev.scores, round);
  }
  if (late) {
    ev.late = true;
    ev.overall = 0;
    ev.improvement = "Time ran out before you submitted this answer. In timed rounds, budget roughly equal time per question.";
  }

  // Follow-up decision
  const st = s.state;
  st.pendingFollowUpMeta = null;
  if (wantFollowUp && answer.trim()) {
    if (ev.follow_up) st.pendingFollowUp = ev.follow_up;
    else if (t.round_key === "coding") {
      const c = CODING_CROSS_QUESTIONS[st.followUps];
      st.pendingFollowUp = c?.prompt ?? null;
      st.pendingFollowUpMeta = c ? { reference: c.reference, key_points: c.key_points } : null;
    } else st.pendingFollowUp = ((t.kind === "main" ? qq : parentQ)?.follow_ups ?? [])[st.followUps] ?? null;
  } else st.pendingFollowUp = null;
  ev.follow_up = st.pendingFollowUp;

  // Adaptive difficulty: up on strong answers, down on weak ones (main questions only)
  if (t.kind === "main") {
    const [lo, hi] = difficultyBand(s);
    st.difficulty = Math.max(lo, Math.min(hi, st.difficulty + (ev.overall - 0.6) * 1.1));
  }

  const answerMeta = { choice: body.choice ?? null, confidence: body.confidence ?? null, language: body.language ?? null, mode: body.mode ?? "text", skipped: Boolean(body.skipped), run: runSummary ? { passed: runSummary.passed, total: runSummary.total } : null };
  await q(`UPDATE session_turns SET answer=$2, answer_meta=$3, evaluation=$4, score=$5, answered_at=now(), draft=NULL WHERE id=$1`, [
    t.id,
    answer,
    JSON.stringify(answerMeta),
    JSON.stringify(ev),
    ev.ungraded ? null : ev.overall,
  ]);
  st.currentTurnId = null;
  await saveState(s);

  if (!ev.ungraded) await recordTopicResult(user.id, g.id, t.topic, ev.overall);
  const spent = Math.min(900, (Date.now() - new Date(t.asked_at).getTime()) / 1000);
  await logActivity(user.id, g.id, spent, 1);
  if (s.kind === "practice") await completeMatching(g.id, (task) => task.type === "practice" && task.topic === t.topic);

  let next: TurnRow | null = null;
  if (!late) next = await nextTurn(s, g, user);
  let report = null;
  if (!next) report = (await finishSession(await loadSession(s.id, user.id), late ? "expired" : "completed")).report;

  const nextQ = next?.question_id ? await getQuestion(next.question_id) : null;
  return {
    evaluation: ev,
    run: runSummary,
    next: next ? publicTurn(next, nextQ, ROUNDS[next.round_key]) : null,
    finished: !next,
    report,
    session: publicSession(await loadSession(s.id, user.id)),
  };
}

/** Run visible sample tests only (no grading) — the "Run" button in the code editor. */
export async function runSamples(userId: string, sessionId: string, turnId: string, code: string, language: Lang) {
  const s = await loadSession(sessionId, userId);
  const t = await one<TurnRow>(`SELECT * FROM session_turns WHERE id=$1 AND session_id=$2`, [turnId, s.id]);
  if (!t?.question_id) throw notFound();
  const qq = await getQuestion(t.question_id);
  if (!qq?.code_spec) throw bad("Not a coding question");
  const fn = qq.code_spec.function_names?.[language] ?? qq.code_spec.function_name;
  return runCode({ language, code, functionName: fn, tests: (qq.code_spec.tests as TestCase[]).filter((x) => !x.hidden) });
}

export async function saveDraft(userId: string, sessionId: string, turnId: string, draft: string) {
  const s = await loadSession(sessionId, userId);
  await q(`UPDATE session_turns SET draft=$3 WHERE id=$1 AND session_id=$2 AND answered_at IS NULL`, [turnId, s.id, draft.slice(0, 20_000)]);
}

export async function recordIntegrity(userId: string, sessionId: string, event: "tab_switch" | "paste_blocked") {
  const s = await loadSession(sessionId, userId);
  const key = event === "tab_switch" ? "tab_switches" : "paste_blocked";
  await q(`UPDATE sessions SET integrity = jsonb_set(integrity, $2, to_jsonb(COALESCE((integrity->>$3)::int,0)+1)) WHERE id=$1`, [s.id, `{${key}}`, key]);
}

export async function abandonSession(userId: string, sessionId: string) {
  const s = await loadSession(sessionId, userId);
  if (s.status !== "active") return publicSession(s);
  if (s.assessed && s.kind !== "diagnostic") return publicSession((await finishSession(s, "completed")) as any);
  await q(`UPDATE sessions SET status='abandoned', ended_at=now() WHERE id=$1`, [s.id]);
  return publicSession(await loadSession(sessionId, userId));
}

// ------------------------------------------------------------------ finishing & reports

function transcriptOf(turns: TurnRow[]) {
  return turns
    .map((t) => `${t.kind === "follow_up" ? "  Follow-up" : `Q${t.idx + 1}`} [${t.topic}, d${t.difficulty}]: ${t.prompt.slice(0, 600)}\n  Answer: ${String(t.answer ?? "(none)").slice(0, 1200)}\n  Score: ${t.score != null ? Math.round(Number(t.score) * 100) + "%" : "n/a"}${t.evaluation?.weak_signal ? ` | note: ${t.evaluation.weak_signal}` : ""}`)
    .join("\n");
}

function scoreTurns(turns: TurnRow[], expected: number) {
  const mains = turns.filter((t) => t.kind === "main");
  const combined = mains.map((m) => {
    const fus = turns.filter((t) => t.parent_turn_id === m.id && t.score != null).map((t) => Number(t.score));
    const base = Number(m.score ?? 0);
    return fus.length ? 0.7 * base + 0.3 * (fus.reduce((a, b) => a + b, 0) / fus.length) : base;
  });
  const denom = Math.max(expected, mains.length, 1);
  const score = (combined.reduce((a, b) => a + b, 0) / denom) * 100;
  const answered = turns.filter((t) => t.evaluation && !t.answer_meta?.skipped && !t.evaluation.ungraded);
  const dims = { accuracy: 0, depth: 0, communication: 0, confidence: 0 };
  for (const t of answered) for (const k of Object.keys(dims) as (keyof typeof dims)[]) dims[k] += t.evaluation!.scores[k] / Math.max(1, answered.length);
  const topicMap = new Map<string, number[]>();
  turns.forEach((t) => t.score != null && topicMap.set(t.topic, [...(topicMap.get(t.topic) ?? []), Number(t.score)]));
  const topics = [...topicMap].map(([topic, xs]) => ({ topic, score: Math.round((xs.reduce((a, b) => a + b, 0) / xs.length) * 100), n: xs.length })).sort((a, b) => a.score - b.score);
  return { score, dims, topics, mains: mains.length };
}

function ruleNotes(topics: { topic: string; score: number }[], turns: TurnRow[], score: number, pass: number): RoundNotes {
  const weak = topics.filter((t) => t.score < 70).map((t) => t.topic);
  const strong = topics.filter((t) => t.score >= 80).map((t) => t.topic);
  const signals = turns.map((t) => t.evaluation?.weak_signal).filter(Boolean) as string[];
  return {
    strengths: strong,
    weak_areas: [...new Set([...weak, ...signals.slice(0, 4)])],
    note_for_next_interviewer: weak.length ? `Probe ${weak.slice(0, 3).join(", ")}.` : "Solid round; raise the bar.",
    summary: score >= pass ? `You cleared this round with ${Math.round(score)}%. Strongest on ${strong.slice(0, 2).join(" and ") || "several topics"}.` : `You scored ${Math.round(score)}% (pass mark ${pass}%). Focus on ${weak.slice(0, 3).join(", ") || "the questions you missed"} before retaking.`,
    revision_focus: weak.slice(0, 4),
  };
}

async function finishSession(s: SessionRow, status: "completed" | "expired") {
  const turns = await turnsOf(s.id);
  const g = (await one<GoalRow>(`SELECT *, to_char(exam_date,'YYYY-MM-DD') AS exam_date FROM goals WHERE id=$1`, [s.goal_id]))!;
  const pass = s.kind === "subject" ? SUBJECT_PASS_MARK : passMarkFor(g.company_type);
  const rounds = goalRounds(g);
  const expected = s.assessed && !s.state.exhausted ? s.state.questionCount : 0;
  const overall = scoreTurns(turns, expected);
  const report: any = {
    kind: s.kind,
    round_key: s.round_key,
    level: s.level,
    level_label: LEVELS[s.level - 1]?.label,
    score: Math.round(overall.score * 10) / 10,
    pass_mark: pass,
    dimensions: Object.fromEntries(Object.entries(overall.dims).map(([k, v]) => [k, Math.round(v * 10) / 10])),
    topics: overall.topics,
    questions: overall.mains,
    integrity: s.integrity,
    expired: status === "expired",
    ai_used: turns.some((t) => t.evaluation?.source === "ai"),
  };
  let verdict: string;

  if (s.kind === "diagnostic") {
    const answered = turns.filter((t) => t.kind === "main" && t.score != null);
    const ability = answered.length ? answered.reduce((a, t) => a + (t.difficulty + (Number(t.score) - 0.55) * 2), 0) / answered.length : 1;
    const prior = EXPERIENCE_PRIOR[g.experience];
    const placed = Math.max(1, Math.min(4, Math.round(0.7 * ability + 0.3 * prior)));
    const byRound: Record<string, number[]> = {};
    answered.forEach((t) => (byRound[t.round_key] = [...(byRound[t.round_key] ?? []), Number(t.score)]));
    report.placement = {
      level: placed,
      label: LEVELS[placed - 1].label,
      ability: Math.round(ability * 100) / 100,
      by_round: Object.fromEntries(Object.entries(byRound).map(([r, xs]) => [r, Math.round((xs.reduce((a, b) => a + b, 0) / xs.length) * 100)])),
    };
    verdict = `Placed at ${LEVELS[placed - 1].label}`;
    await q(`UPDATE goals SET placed_level=$2, diagnostic=$3 WHERE id=$1`, [g.id, placed, JSON.stringify(report)]);
    const plan = await createPlan({ ...g, placed_level: placed });
    report.plan = { days: plan.days.length, daily_minutes: plan.dailyMinutes, warnings: plan.warnings };
  } else if (s.kind === "final_mock") {
    const byRound = s.state.sub!.rounds
      .map((r) => {
        const rt = turns.filter((t) => t.round_key === r);
        if (!rt.length) return null;
        return { round_key: r, label: ROUNDS[r].label, interviewer: ROUNDS[r].persona.name, ...scoreTurns(rt, s.state.sub!.counts[r]) };
      })
      .filter(Boolean) as any[];
    const weights = COMPANY_PROFILES[g.company_type].roundWeights;
    const wsum = byRound.reduce((a, r) => a + (weights[r.round_key as RoundKey] ?? 1), 0) || 1;
    report.score = Math.round((byRound.reduce((a, r) => a + r.score * (weights[r.round_key as RoundKey] ?? 1), 0) / wsum) * 10) / 10;
    report.rounds = byRound.map((r) => ({ round_key: r.round_key, label: r.label, interviewer: r.interviewer, score: Math.round(r.score), passed: r.score >= pass }));
    const ruleHire = report.score >= pass && byRound.every((r) => r.score >= pass - 15);
    const ai = await tryAI(() =>
      hiringDecision({
        userId: s.user_id,
        companyStyle: companyStyle(g, null),
        passMark: pass,
        summary: byRound.map((r) => `${r.label} (${r.interviewer}): ${Math.round(r.score)}%`).join("\n") + "\n\n" + transcriptOf(turns).slice(0, 20000),
      }),
    );
    report.hiring = ai ?? {
      decision: ruleHire ? (report.score >= pass + 10 ? "strong_hire" : "hire") : report.score >= pass - 10 ? "lean_no_hire" : "no_hire",
      rationale: ruleHire ? "Cleared the bar in every round of the loop." : `Below the bar in: ${byRound.filter((r) => r.score < pass).map((r) => r.label).join(", ")}.`,
      top_strengths: byRound.filter((r) => r.score >= pass).map((r) => r.label),
      blocking_concerns: byRound.filter((r) => r.score < pass - 15).map((r) => `${r.label}: ${Math.round(r.score)}%`),
      next_steps: byRound.filter((r) => r.score < pass).map((r) => `Retake ${r.label} practice at this level`),
    };
    verdict = ["strong_hire", "hire"].includes(report.hiring.decision) ? "Hire" : "No hire";
    report.passed = verdict === "Hire";
  } else if (s.kind === "subject") {
    const subj = SUBJECTS[s.subject_key ?? ""];
    report.subject = { key: s.subject_key, label: subj?.label ?? s.subject_key, group: subj?.group };
    report.passed = overall.score >= pass;
    verdict = overall.score >= 85 ? "Strong" : report.passed ? "Good" : "Needs practice";
  } else {
    report.passed = overall.score >= pass;
    verdict = report.passed ? "Ready" : "Needs practice";
  }

  // Interviewer notes for later rounds + candidate summary
  const notesRound = s.kind === "final_mock" ? "final_mock" : s.round_key;
  const conversational = ROUNDS[notesRound]?.conversational;
  const aiNotes =
    s.kind !== "diagnostic" && conversational && turns.some((t) => t.answer)
      ? await tryAI(() => roundNotes({ userId: s.user_id, persona: ROUNDS[notesRound].persona, round: notesRound, transcript: transcriptOf(turns), score: report.score, passMark: pass }))
      : null;
  const notes = aiNotes ?? ruleNotes(overall.topics, turns, report.score, pass);
  report.notes = { strengths: notes.strengths, weak_areas: notes.weak_areas, summary: notes.summary, revision_focus: notes.revision_focus };
  if (s.kind !== "diagnostic" && s.kind !== "subject") {
    await q(`INSERT INTO round_notes (user_id, goal_id, session_id, round_key, notes) VALUES ($1,$2,$3,$4,$5)`, [s.user_id, g.id, s.id, notesRound, JSON.stringify(notes)]);
  }

  // Missed-question concept list for targeted revision
  report.revision = turns
    .filter((t) => t.kind === "main" && Number(t.score ?? 0) < 0.7)
    .slice(0, 8)
    .map((t) => ({ topic: t.topic, prompt: t.prompt.slice(0, 200), concept: t.evaluation?.explanation?.concept ?? "", improvement: t.evaluation?.improvement ?? "" }));
  // Lessons for what was missed: every graded main question under 70%, matched to its lesson section
  const missedTurns = turns.filter((t) => t.kind === "main" && t.score != null && Number(t.score) < 0.7);
  const subOf = new Map(
    (await q<{ id: string; subtopic: string }>(`SELECT id, subtopic FROM questions WHERE id = ANY($1::uuid[])`, [missedTurns.map((t) => t.question_id).filter(Boolean)])).map((r) => [r.id, r.subtopic]),
  );
  report.learn = learnLinks(missedTurns.map((t) => ({ topic: t.topic, subtopic: t.question_id ? (subOf.get(t.question_id) ?? null) : null })));

  if ((s.kind === "round" || s.kind === "final_mock") && s.assessed) {
    await q(
      `INSERT INTO round_progress (goal_id, level, round_key, best_score, last_score, attempts, passed, updated_at) VALUES ($1,$2,$3,$4,$4,1,$5,now())
       ON CONFLICT (goal_id, level, round_key) DO UPDATE SET best_score = GREATEST(round_progress.best_score, $4), last_score = $4,
         attempts = round_progress.attempts + 1, passed = round_progress.passed OR $5, updated_at = now()`,
      [g.id, s.level, s.round_key, report.score, Boolean(report.passed)],
    );
    await completeMatching(g.id, (t) => (t.type === "round" || t.type === "mock") && t.round_key === s.round_key && t.level === s.level);
    if (!report.passed) {
      const topics = notes.revision_focus?.length ? notes.revision_focus : overall.topics.filter((t) => t.score < 70).map((t) => t.topic);
      await addRevisionTasks(g.id, s.round_key, s.level, topics.length ? topics : overall.topics.slice(0, 2).map((t) => t.topic));
      report.retake = { fresh_questions: true, message: "Your revision tasks are on today's plan. The retake uses questions you haven't seen." };
    }
    const map = roadmap(rounds, g.placed_level, await progressRows(g.id), g.company_type);
    const lvl = map.find((l) => l.level === s.level);
    const idx = rounds.indexOf(s.round_key);
    const nextRound = rounds[idx + 1];
    report.unlocked = report.passed && nextRound ? { round_key: nextRound, label: ROUNDS[nextRound].label } : null;
    report.level_completed = Boolean(lvl?.completed);
  }

  await q(`UPDATE sessions SET status=$2, ended_at=now(), score=$3, verdict=$4, report=$5 WHERE id=$1`, [s.id, status, report.score, verdict, JSON.stringify(report)]);
  return { report, verdict };
}

export { ROLES };
