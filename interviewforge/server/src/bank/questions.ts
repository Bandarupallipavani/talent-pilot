import { q, one, vec } from "../db";
import { embed, dupThreshold } from "./embeddings";
import type { QuestionInput, QuestionRow } from "./schema";
import type { QType, RoundKey } from "../domain/catalog";

const COLS = `id, external_id, role_key, round_key, topic, subtopic, difficulty, qtype, companies, year_asked, prompt, options,
  correct_answer, explanation, common_mistakes, follow_ups, phrasing_tip, key_points, code_spec, source, status, times_served`;

export async function getQuestion(id: string): Promise<QuestionRow | null> {
  return one<QuestionRow>(`SELECT ${COLS} FROM questions WHERE id = $1`, [id]);
}

export interface InsertResult {
  id: string | null;
  duplicateOf?: string;
  similarity?: number;
}

/** Find the most similar existing question in the same round (any status except rejected). */
export async function nearestDuplicate(prompt: string, round: string, excludeId?: string) {
  const { model, vector } = await embed(prompt);
  const hit = await one<{ id: string; sim: number }>(
    `SELECT id, 1 - (embedding <=> $1::vector) AS sim FROM questions
      WHERE embedding_model = $2 AND round_key = $3 AND status <> 'rejected' AND ($4::uuid IS NULL OR id <> $4::uuid)
      ORDER BY embedding <=> $1::vector LIMIT 1`,
    [vec(vector), model, round, excludeId ?? null],
  );
  return { model, vector, hit: hit && hit.sim >= dupThreshold(model) ? hit : null, nearest: hit };
}

/** Insert with global duplicate check. Upserts by external_id when present (idempotent seeding/imports). */
export async function insertQuestion(
  input: QuestionInput,
  meta: { source: "curated" | "ai" | "import"; status: "approved" | "pending"; createdBy?: string | null; validation?: unknown; skipDupCheck?: boolean },
): Promise<InsertResult> {
  const existing = input.external_id ? await one<{ id: string }>(`SELECT id FROM questions WHERE external_id = $1`, [input.external_id]) : null;
  const dup = await nearestDuplicate(input.prompt, input.round_key, existing?.id);
  if (dup.hit && !meta.skipDupCheck && !existing) return { id: null, duplicateOf: dup.hit.id, similarity: Number(dup.hit.sim) };

  const params = [
    input.external_id ?? null,
    input.role_key,
    input.round_key,
    input.topic,
    input.subtopic,
    input.difficulty,
    input.qtype,
    input.companies,
    input.year_asked ?? null,
    input.prompt,
    input.options ? JSON.stringify(input.options) : null,
    input.correct_answer,
    JSON.stringify(input.explanation ?? {}),
    input.common_mistakes,
    input.follow_ups,
    input.phrasing_tip,
    input.key_points,
    input.code_spec ? JSON.stringify(input.code_spec) : null,
    meta.source,
    meta.status,
    meta.validation ? JSON.stringify(meta.validation) : null,
    vec(dup.vector),
    dup.model,
    meta.createdBy ?? null,
  ];
  if (existing) {
    // $1..$18 are the content columns (same order as the INSERT), then embedding + model.
    await q(
      `UPDATE questions SET role_key=$2, round_key=$3, topic=$4, subtopic=$5, difficulty=$6, qtype=$7, companies=$8, year_asked=$9, prompt=$10,
        options=$11, correct_answer=$12, explanation=$13, common_mistakes=$14, follow_ups=$15, phrasing_tip=$16, key_points=$17, code_spec=$18,
        embedding=$19::vector, embedding_model=$20, updated_at=now() WHERE external_id=$1`,
      [...params.slice(0, 18), vec(dup.vector), dup.model],
    );
    return { id: existing.id };
  }
  const row = await one<{ id: string }>(
    `INSERT INTO questions (external_id, role_key, round_key, topic, subtopic, difficulty, qtype, companies, year_asked, prompt, options,
      correct_answer, explanation, common_mistakes, follow_ups, phrasing_tip, key_points, code_spec, source, status, validation, embedding, embedding_model, created_by)
     VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21,$22::vector,$23,$24) RETURNING id`,
    params,
  );
  return { id: row!.id };
}

export interface PickOptions {
  userId: string;
  roleKey: string;
  round: RoundKey;
  topic: string;
  difficulty: number;
  qtypes: QType[];
  companyTags: string[];
  excludeIds?: string[];
}

/**
 * Bank-first selection: an approved, never-seen-by-this-user question for the round/topic/difficulty,
 * preferring company-tagged and less-served items. Candidates semantically identical to something the
 * user has already seen are skipped (catches re-worded duplicates across sources).
 */
export async function pickUnseen(o: PickOptions): Promise<QuestionRow | null> {
  const candidates = await q<QuestionRow & { model: string }>(
    `SELECT ${COLS}, embedding_model AS model FROM questions qq
      WHERE status = 'approved' AND round_key = $1 AND topic = $2 AND difficulty = $3 AND qtype = ANY($4)
        AND ($5::text IS NOT NULL) -- questions are scoped by topic; role_key is a tag
        AND NOT EXISTS (SELECT 1 FROM user_question_history h WHERE h.user_id = $6 AND h.question_id = qq.id)
        AND NOT (id = ANY($8::uuid[]))
      ORDER BY (companies && $7::text[]) DESC, ('most-asked' = ANY(companies)) DESC, times_served ASC, random()
      LIMIT 6`,
    [o.round, o.topic, o.difficulty, o.qtypes, o.roleKey, o.userId, o.companyTags, o.excludeIds ?? []],
  );
  for (const c of candidates) {
    const seenTwin = await one(
      `SELECT 1 FROM user_question_history h JOIN questions s ON s.id = h.question_id
        WHERE h.user_id = $1 AND s.embedding_model = $3 AND s.round_key = $4
          AND 1 - (s.embedding <=> (SELECT embedding FROM questions WHERE id = $2)) >= $5 LIMIT 1`,
      [o.userId, c.id, c.model, o.round, dupThreshold(c.model)],
    );
    if (!seenTwin) return c;
    await markSeen(o.userId, c.id); // treat the twin as seen so it is never offered again
  }
  return null;
}

/** Practice fallback (subject tests): the least-recently seen question on these topics, excluding this session's. */
export async function pickSeenForPractice(o: { userId: string; round: string; topics: string[]; qtypes: string[]; excludeIds: string[] }): Promise<QuestionRow | null> {
  return one<QuestionRow>(
    `SELECT ${COLS} FROM questions qq JOIN user_question_history h ON h.question_id = qq.id AND h.user_id = $1
      WHERE qq.status = 'approved' AND qq.round_key = $2 AND qq.topic = ANY($3) AND qq.qtype = ANY($4) AND NOT (qq.id = ANY($5::uuid[]))
      ORDER BY h.seen_at ASC NULLS FIRST, random() LIMIT 1`,
    [o.userId, o.round, o.topics, o.qtypes, o.excludeIds],
  );
}

export async function markSeen(userId: string, questionId: string) {
  await q(`INSERT INTO user_question_history (user_id, question_id) VALUES ($1,$2) ON CONFLICT (user_id, question_id) DO UPDATE SET seen_at = now()`, [userId, questionId]);
  await q(`UPDATE questions SET times_served = times_served + 1 WHERE id = $1`, [questionId]);
}

export async function countUnseen(userId: string, round: string, topic: string, difficulty: number) {
  const r = await one<{ n: string }>(
    `SELECT count(*) n FROM questions qq WHERE status='approved' AND round_key=$1 AND topic=$2 AND difficulty=$3
       AND NOT EXISTS (SELECT 1 FROM user_question_history h WHERE h.user_id=$4 AND h.question_id=qq.id)`,
    [round, topic, difficulty, userId],
  );
  return Number(r?.n ?? 0);
}

export async function recentPrompts(round: string, topic: string, limit = 25) {
  return (await q<{ prompt: string }>(`SELECT prompt FROM questions WHERE round_key=$1 AND topic=$2 ORDER BY created_at DESC LIMIT $3`, [round, topic, limit])).map(
    (r) => r.prompt.slice(0, 220),
  );
}
