import { Router } from "express";
import multer from "multer";
import { z } from "zod";
import { one, q } from "../db";
import { bad, h, notFound, parse } from "../lib/http";
import { requireRole } from "../lib/auth";
import { insertQuestion, nearestDuplicate } from "../bank/questions";
import { QuestionInputSchema } from "../bank/schema";
import { parseUpload, validateRows } from "../bank/import";
import { generateAndStore } from "../bank/generator";
import { aiStatus } from "../ai/client";
import { COMPANY_PROFILES, ROUNDS, type RoundKey } from "../domain/catalog";
import { randomToken } from "../lib/crypto";
import { readiness } from "../domain/progress";
import { roundsFor, type CompanyType, type Experience } from "../domain/catalog";

export const admin = Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 10 * 1024 * 1024 } });

// ======================================================= platform admin
const A = requireRole("admin");

admin.get(
  "/admin/stats",
  A,
  h(async () => ({
    users: (await one(`SELECT count(*)::int n, count(*) FILTER (WHERE last_active_at > now() - interval '7 days')::int active7 FROM users`))!,
    questions: await q(`SELECT round_key, status, source, count(*)::int n FROM questions GROUP BY 1,2,3 ORDER BY 1,2,3`),
    flags_open: (await one(`SELECT count(*)::int n FROM question_flags WHERE status='open'`))!.n,
    feedback_open: (await one(`SELECT count(*)::int n FROM feedback WHERE status='open'`))!.n,
    ai: {
      ...aiStatus(),
      today: await one(`SELECT count(*)::int calls, COALESCE(sum(input_tokens),0)::int input_tokens, COALESCE(sum(output_tokens),0)::int output_tokens, count(*) FILTER (WHERE NOT ok)::int failures FROM ai_usage WHERE created_at >= current_date`),
      by_task: await q(`SELECT task, count(*)::int calls, COALESCE(sum(input_tokens+output_tokens),0)::int tokens FROM ai_usage WHERE created_at >= current_date - 6 GROUP BY 1 ORDER BY 3 DESC`),
    },
  })),
);

admin.get(
  "/admin/questions",
  A,
  h(async (req) => {
    const f = parse(
      z.object({
        status: z.string().optional(),
        round_key: z.string().optional(),
        topic: z.string().optional(),
        source: z.string().optional(),
        search: z.string().max(200).optional(),
        page: z.coerce.number().int().min(1).default(1),
      }),
      req.query,
    );
    const where: string[] = [];
    const p: unknown[] = [];
    const add = (sql: string, v: unknown) => {
      p.push(v);
      where.push(sql.replace("?", `$${p.length}`));
    };
    if (f.status) add("status = ?", f.status);
    if (f.round_key) add("round_key = ?", f.round_key);
    if (f.topic) add("topic = ?", f.topic);
    if (f.source) add("source = ?", f.source);
    if (f.search) add("prompt ILIKE ?", `%${f.search}%`);
    const w = where.length ? `WHERE ${where.join(" AND ")}` : "";
    const total = (await one<{ n: number }>(`SELECT count(*)::int n FROM questions ${w}`, p))!.n;
    p.push((f.page - 1) * 50);
    const rows = await q(
      `SELECT id, external_id, round_key, topic, subtopic, difficulty, qtype, companies, prompt, source, status, times_served, created_at,
         (SELECT count(*)::int FROM question_flags fl WHERE fl.question_id = questions.id AND fl.status='open') AS open_flags
       FROM questions ${w} ORDER BY created_at DESC LIMIT 50 OFFSET $${p.length}`,
      p,
    );
    return { total, page: f.page, rows, topics: await q(`SELECT DISTINCT round_key, topic FROM questions ORDER BY 1,2`) };
  }),
);

admin.get(
  "/admin/questions/:id",
  A,
  h(async (req) => {
    const row = await one(`SELECT * FROM questions WHERE id = $1`, [req.params.id]);
    if (!row) throw notFound();
    delete row.embedding;
    const flags = await q(`SELECT f.*, u.email FROM question_flags f LEFT JOIN users u ON u.id = f.user_id WHERE question_id = $1 ORDER BY created_at DESC`, [req.params.id]);
    return { question: row, flags };
  }),
);

admin.post(
  "/admin/questions",
  A,
  h(async (req) => {
    const input = parse(QuestionInputSchema, req.body);
    const r = await insertQuestion(input, { source: "curated", status: "approved", createdBy: req.user!.id });
    if (!r.id) throw bad(`Looks like a duplicate of an existing question (similarity ${(r.similarity! * 100).toFixed(0)}%)`, "duplicate");
    return { id: r.id };
  }),
);

admin.put(
  "/admin/questions/:id",
  A,
  h(async (req) => {
    const input = parse(QuestionInputSchema, req.body);
    const cur = await one(`SELECT id FROM questions WHERE id=$1`, [req.params.id]);
    if (!cur) throw notFound();
    const d = await nearestDuplicate(input.prompt, input.round_key, String(req.params.id));
    await q(
      `UPDATE questions SET role_key=$2, round_key=$3, topic=$4, subtopic=$5, difficulty=$6, qtype=$7, companies=$8, year_asked=$9, prompt=$10, options=$11,
        correct_answer=$12, explanation=$13, common_mistakes=$14, follow_ups=$15, phrasing_tip=$16, key_points=$17, code_spec=$18, embedding=$19::vector,
        embedding_model=$20, updated_at=now() WHERE id=$1`,
      [
        req.params.id, input.role_key, input.round_key, input.topic, input.subtopic, input.difficulty, input.qtype, input.companies, input.year_asked ?? null,
        input.prompt, input.options ? JSON.stringify(input.options) : null, input.correct_answer, JSON.stringify(input.explanation), input.common_mistakes,
        input.follow_ups, input.phrasing_tip, input.key_points, input.code_spec ? JSON.stringify(input.code_spec) : null,
        `[${d.vector.map((x) => x.toFixed(6)).join(",")}]`, d.model,
      ],
    );
    return { ok: true, possible_duplicate: d.hit?.id ?? null };
  }),
);

admin.patch(
  "/admin/questions/:id/status",
  A,
  h(async (req) => {
    const { status } = parse(z.object({ status: z.enum(["approved", "pending", "rejected", "flagged"]) }), req.body);
    const r = await q(`UPDATE questions SET status=$2, updated_at=now() WHERE id=$1 RETURNING id`, [req.params.id, status]);
    if (!r.length) throw notFound();
    if (status === "approved" || status === "rejected") await q(`UPDATE question_flags SET status='resolved', resolution=$2 WHERE question_id=$1 AND status='open'`, [req.params.id, `question ${status}`]);
    return { ok: true };
  }),
);

admin.delete(
  "/admin/questions/:id",
  A,
  h(async (req) => {
    await q(`DELETE FROM questions WHERE id=$1`, [req.params.id]);
    return { ok: true };
  }),
);

/** Bulk upload: ?dry_run=1 validates only and reports row errors. */
admin.post(
  "/admin/questions/import",
  A,
  upload.single("file"),
  h(async (req) => {
    if (!req.file) throw bad("Attach a .csv, .xlsx or .json file");
    const dryRun = req.query.dry_run === "1";
    let rows: Record<string, unknown>[];
    try {
      rows = await parseUpload(req.file.originalname, req.file.buffer);
    } catch (e) {
      throw bad((e as Error).message);
    }
    if (rows.length > 5000) throw bad("Max 5000 rows per upload");
    const { valid, errors } = validateRows(rows);
    if (dryRun) return { dry_run: true, total: rows.length, valid: valid.length, errors };
    let inserted = 0;
    const duplicates: { row: number; duplicate_of: string; similarity: number }[] = [];
    for (const v of valid) {
      const r = await insertQuestion(v.data, { source: "import", status: "approved", createdBy: req.user!.id });
      if (r.id) inserted++;
      else duplicates.push({ row: v.row, duplicate_of: r.duplicateOf!, similarity: Math.round(r.similarity! * 100) / 100 });
    }
    return { total: rows.length, inserted, duplicates, errors };
  }),
);

admin.post(
  "/admin/questions/generate",
  A,
  h(async (req) => {
    const b = parse(
      z.object({
        round_key: z.enum(["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr"]),
        topic: z.string().min(1).max(80),
        difficulty: z.number().int().min(1).max(4),
        count: z.number().int().min(1).max(5).default(3),
        company: z.string().max(80).optional(),
        company_type: z.enum(["startup", "service", "product", "top-tier"]).optional(),
      }),
      req.body,
    );
    if (!aiStatus().configured) throw bad("AI is not configured (set ANTHROPIC_API_KEY)");
    const round = ROUNDS[b.round_key as RoundKey];
    return generateAndStore({
      userId: req.user!.id,
      roleKey: "fullstack",
      round: b.round_key,
      topic: b.topic,
      difficulty: b.difficulty,
      qtype: round.qtypes[0],
      count: b.count,
      company: b.company,
      companyStyle: b.company_type ? COMPANY_PROFILES[b.company_type].style : undefined,
    });
  }),
);

admin.get(
  "/admin/flags",
  A,
  h(async (req) => ({
    flags: await q(
      `SELECT f.id, f.reason, f.details, f.status, f.created_at, f.question_id, qq.prompt, qq.topic, qq.round_key, qq.status AS question_status, u.email
         FROM question_flags f JOIN questions qq ON qq.id = f.question_id LEFT JOIN users u ON u.id = f.user_id
        WHERE ($1 = '' OR f.status = $1) ORDER BY f.created_at DESC LIMIT 200`,
      [String(req.query.status ?? "open")],
    ),
  })),
);

admin.patch(
  "/admin/flags/:id",
  A,
  h(async (req) => {
    const b = parse(z.object({ status: z.enum(["resolved", "dismissed", "open"]), resolution: z.string().max(1000).optional() }), req.body);
    await q(`UPDATE question_flags SET status=$2, resolution=$3 WHERE id=$1`, [req.params.id, b.status, b.resolution ?? null]);
    return { ok: true };
  }),
);

admin.get(
  "/admin/feedback",
  A,
  h(async () => ({ feedback: await q(`SELECT f.*, u.email FROM feedback f LEFT JOIN users u ON u.id = f.user_id ORDER BY f.created_at DESC LIMIT 200`) })),
);
admin.patch(
  "/admin/feedback/:id",
  A,
  h(async (req) => {
    const { status } = parse(z.object({ status: z.enum(["open", "closed"]) }), req.body);
    await q(`UPDATE feedback SET status=$2 WHERE id=$1`, [req.params.id, status]);
    return { ok: true };
  }),
);

admin.get(
  "/admin/colleges",
  A,
  h(async () => ({
    colleges: await q(`SELECT c.*, (SELECT count(*)::int FROM users u WHERE u.college_id = c.id AND u.role='student') AS students FROM colleges c ORDER BY name`),
  })),
);
admin.post(
  "/admin/colleges",
  A,
  h(async (req) => {
    const b = parse(z.object({ name: z.string().trim().min(2).max(160), admin_email: z.string().email().optional() }), req.body);
    const code = randomToken(6).replace(/[^A-Za-z0-9]/g, "").slice(0, 8).toUpperCase();
    const c = await one(`INSERT INTO colleges (name, join_code) VALUES ($1,$2) RETURNING *`, [b.name, code]);
    if (b.admin_email) {
      const u = await one(`UPDATE users SET role='college_admin', college_id=$2 WHERE email=$1 RETURNING id`, [b.admin_email.toLowerCase(), c.id]);
      if (!u) return { college: c, warning: "College created, but no user with that email exists yet. They should sign up, then you can assign them." };
    }
    return { college: c };
  }),
);
admin.post(
  "/admin/colleges/:id/admins",
  A,
  h(async (req) => {
    const { email } = parse(z.object({ email: z.string().email() }), req.body);
    const u = await one(`UPDATE users SET role='college_admin', college_id=$2 WHERE email=$1 RETURNING id`, [email.toLowerCase(), req.params.id]);
    if (!u) throw notFound("No user with that email");
    return { ok: true };
  }),
);

// ======================================================= college admin: batch tracking
const C = requireRole("college_admin", "admin");

async function collegeRows(collegeId: string, batch?: string) {
  const students = await q<any>(
    `SELECT u.id, u.name, u.email, u.batch, u.last_active_at,
            g.id AS goal_id, g.experience, g.company_type, g.placed_level, g.role_key, g.mode, g.company_name,
            (SELECT COALESCE(sum(seconds),0)::int FROM study_log s WHERE s.user_id = u.id AND s.day >= current_date - 6) AS week_seconds,
            (SELECT COALESCE(sum(questions),0)::int FROM study_log s WHERE s.user_id = u.id) AS total_questions
       FROM users u LEFT JOIN LATERAL (SELECT * FROM goals WHERE user_id = u.id ORDER BY is_active DESC, created_at DESC LIMIT 1) g ON true
      WHERE u.college_id = $1 AND u.role = 'student' AND ($2 = '' OR u.batch = $2) ORDER BY u.name`,
    [collegeId, batch ?? ""],
  );
  for (const s of students) {
    if (!s.goal_id) continue;
    const rows = await q<any>(`SELECT level, round_key, best_score::float best_score, last_score::float last_score, attempts, passed FROM round_progress WHERE goal_id=$1`, [s.goal_id]);
    s.rounds_passed = rows.filter((r) => r.passed).length;
    s.readiness = readiness(roundsFor(s.role_key, s.experience as Experience), rows, s.company_type as CompanyType).score;
  }
  return students;
}

admin.get(
  "/college/overview",
  C,
  h(async (req) => {
    const collegeId = req.user!.role === "admin" ? String(req.query.college_id ?? req.user!.college_id ?? "") : req.user!.college_id;
    if (!collegeId) throw bad("No college linked to this account");
    const college = await one(`SELECT * FROM colleges WHERE id = $1`, [collegeId]);
    const students = await collegeRows(collegeId, req.query.batch ? String(req.query.batch) : undefined);
    const batches = await q(`SELECT DISTINCT batch FROM users WHERE college_id=$1 AND batch IS NOT NULL ORDER BY batch`, [collegeId]);
    const withGoal = students.filter((s: any) => s.goal_id);
    return {
      college,
      batches: batches.map((b: any) => b.batch),
      summary: {
        students: students.length,
        onboarded: withGoal.length,
        active_7d: students.filter((s: any) => s.week_seconds > 0).length,
        avg_readiness: withGoal.length ? Math.round(withGoal.reduce((a: number, s: any) => a + (s.readiness ?? 0), 0) / withGoal.length) : 0,
      },
      students,
    };
  }),
);

admin.get(
  "/college/export.csv",
  C,
  h(async (req, res) => {
    const collegeId = req.user!.role === "admin" ? String(req.query.college_id ?? "") : req.user!.college_id;
    if (!collegeId) throw bad("No college linked");
    const students = await collegeRows(collegeId, req.query.batch ? String(req.query.batch) : undefined);
    const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const lines = [
      ["Name", "Email", "Batch", "Target", "Placed level", "Readiness %", "Rounds passed", "Study min (7d)", "Questions", "Last active"].join(","),
      ...students.map((s: any) =>
        [s.name, s.email, s.batch, s.company_name || s.company_type, s.placed_level, s.readiness ?? "", s.rounds_passed ?? 0, Math.round((s.week_seconds ?? 0) / 60), s.total_questions, new Date(s.last_active_at).toISOString().slice(0, 10)].map(esc).join(","),
      ),
    ];
    res.setHeader("Content-Type", "text/csv; charset=utf-8");
    res.setHeader("Content-Disposition", `attachment; filename="batch-progress.csv"`);
    res.send("﻿" + lines.join("\n"));
  }),
);
