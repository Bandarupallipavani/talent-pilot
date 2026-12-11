import { Router } from "express";
import multer from "multer";
import { z } from "zod";
import { one, q } from "../db";
import { bad, h, parse } from "../lib/http";
import { requireAuth } from "../lib/auth";
import { encrypt } from "../lib/crypto";
import { rateLimit } from "../lib/ratelimit";
import { COMPANY_PROFILES, LANGUAGES, LEVELS, ROLES, ROUNDS, roundsFor } from "../domain/catalog";
import { loadGoal, type GoalRow } from "../services/goals";
import { extractDocument, MAX_UPLOAD_BYTES, redactContacts, sanitizeText } from "../services/documents";
import { analyzeJD, gapAnalysis, inferRole, profileResume } from "../services/jd";
import { createPlan, getPlan, setTaskDone } from "../services/plan";
import { aiStatus } from "../ai/client";
import { runnerAvailable } from "../runner/sandbox";

export const goals = Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: MAX_UPLOAD_BYTES, files: 2 } });

let runnerOk: boolean | null = null;
goals.get(
  "/catalog",
  h(async () => {
    if (runnerOk === null) runnerOk = runnerAvailable();
    return {
      roles: Object.values(ROLES).map((r) => ({ key: r.key, label: r.label, phase: r.phase, rounds: r.rounds })),
      rounds: Object.values(ROUNDS).map((r) => ({
        key: r.key,
        label: r.label,
        short: r.short,
        persona: r.persona,
        question_count: r.questionCount,
        time_limit_min: r.timeLimitMin,
        min_experience: r.minExperience ?? null,
        qtypes: r.qtypes,
      })),
      levels: LEVELS,
      companies: Object.values(COMPANY_PROFILES).map((c) => ({ key: c.key, label: c.label, required_level: c.requiredLevel, pass_mark: c.passMark, style: c.style })),
      languages: LANGUAGES,
      ai: aiStatus(),
      runner: runnerOk,
    };
  }),
);

const GoalBody = z.object({
  role_key: z.string().default("fullstack"),
  experience: z.enum(["fresher", "1-3", "3-5", "5+"]),
  daily_hours: z.coerce.number().int().min(1).max(12),
  company_type: z.enum(["startup", "service", "product", "top-tier"]),
  company_name: z.string().trim().max(100).optional().or(z.literal("")),
  exam_date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().or(z.literal("")),
  resume_text: z.string().max(60_000).optional(),
});

async function readResume(file?: Express.Multer.File, pasted?: string) {
  if (file) return redactContacts((await extractDocument(file.buffer)).text);
  if (pasted?.trim()) return redactContacts(sanitizeText(pasted).text);
  return null;
}

export const publicGoal = (g: GoalRow) => ({
  id: g.id,
  mode: g.mode,
  role_key: g.role_key,
  role_label: ROLES[g.role_key]?.label ?? g.role_key,
  experience: g.experience,
  daily_hours: g.daily_hours,
  company_type: g.company_type,
  company_label: COMPANY_PROFILES[g.company_type].label,
  company_name: g.company_name,
  exam_date: g.exam_date,
  jd_id: g.jd_id,
  has_resume: Boolean(g.resume_enc),
  resume_profile: g.resume_profile,
  placed_level: g.placed_level,
  placed_label: g.placed_level ? LEVELS[g.placed_level - 1].label : null,
  rounds: roundsFor(g.role_key, g.experience),
  is_active: g.is_active,
  created_at: g.created_at,
});

goals.post(
  "/goals",
  requireAuth,
  rateLimit(10, "goal_create"),
  upload.single("resume"),
  h(async (req) => {
    const b = parse(GoalBody, req.body);
    if (!ROLES[b.role_key]) throw bad("Unknown role");
    if (b.exam_date && b.exam_date < new Date().toISOString().slice(0, 10)) throw bad("Exam date must be in the future");
    const resume = await readResume(req.file, b.resume_text);
    const profile = resume ? await profileResume(req.user!.id, resume) : null;
    await q(`UPDATE goals SET is_active = false WHERE user_id = $1`, [req.user!.id]);
    const g = await one<GoalRow>(
      `INSERT INTO goals (user_id, mode, role_key, experience, daily_hours, company_type, company_name, exam_date, resume_enc, resume_profile)
       VALUES ($1,'role',$2,$3,$4,$5,$6,$7,$8,$9) RETURNING *, to_char(exam_date,'YYYY-MM-DD') AS exam_date`,
      [req.user!.id, b.role_key, b.experience, b.daily_hours, b.company_type, b.company_name || null, b.exam_date || null, resume ? encrypt(resume) : null, profile ? JSON.stringify(profile) : null],
    );
    return { goal: publicGoal(g!) };
  }),
);

goals.get(
  "/goals",
  requireAuth,
  h(async (req) => {
    const rows = await q<GoalRow & { company: string | null; jd_title: string | null }>(
      `SELECT g.*, to_char(g.exam_date,'YYYY-MM-DD') AS exam_date, j.company, j.title AS jd_title FROM goals g LEFT JOIN job_descriptions j ON j.id = g.jd_id
        WHERE g.user_id = $1 ORDER BY g.is_active DESC, g.created_at DESC`,
      [req.user!.id],
    );
    return { goals: rows.map((g) => ({ ...publicGoal(g), jd_company: g.company, jd_title: g.jd_title })) };
  }),
);

goals.get(
  "/goals/:id",
  requireAuth,
  h(async (req) => ({ goal: publicGoal(await loadGoal(String(req.params.id), req.user!.id)) })),
);

goals.patch(
  "/goals/:id",
  requireAuth,
  h(async (req) => {
    const g = await loadGoal(String(req.params.id), req.user!.id);
    const b = parse(
      z.object({
        daily_hours: z.coerce.number().int().min(1).max(12).optional(),
        exam_date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).nullable().optional(),
        company_type: z.enum(["startup", "service", "product", "top-tier"]).optional(),
        activate: z.boolean().optional(),
        rebuild_plan: z.boolean().optional(),
      }),
      req.body,
    );
    if (b.activate) await q(`UPDATE goals SET is_active = (id = $2) WHERE user_id = $1`, [req.user!.id, g.id]);
    const updated = (await one<GoalRow>(
      `UPDATE goals SET daily_hours = COALESCE($2, daily_hours), exam_date = CASE WHEN $3::boolean THEN $4::date ELSE exam_date END,
         company_type = COALESCE($5, company_type) WHERE id = $1 RETURNING *, to_char(exam_date,'YYYY-MM-DD') AS exam_date`,
      [g.id, b.daily_hours ?? null, b.exam_date !== undefined, b.exam_date ?? null, b.company_type ?? null],
    ))!;
    let plan = null;
    if ((b.rebuild_plan || b.daily_hours || b.exam_date !== undefined) && updated.placed_level) plan = await createPlan(updated);
    return { goal: publicGoal(updated), plan_rebuilt: Boolean(plan) };
  }),
);

goals.delete(
  "/goals/:id/resume",
  requireAuth,
  h(async (req) => {
    const g = await loadGoal(String(req.params.id), req.user!.id);
    await q(`UPDATE goals SET resume_enc = NULL, resume_profile = NULL WHERE id = $1`, [g.id]);
    return { ok: true };
  }),
);

goals.post(
  "/goals/:id/resume",
  requireAuth,
  upload.single("resume"),
  h(async (req) => {
    const g = await loadGoal(String(req.params.id), req.user!.id);
    const resume = await readResume(req.file, req.body?.resume_text);
    if (!resume) throw bad("Attach a resume file or paste its text");
    const profile = await profileResume(req.user!.id, resume);
    await q(`UPDATE goals SET resume_enc = $2, resume_profile = $3 WHERE id = $1`, [g.id, encrypt(resume), JSON.stringify(profile)]);
    return { profile };
  }),
);

// ---------------------------------------------------------------- plan

goals.get(
  "/goals/:id/plan",
  requireAuth,
  h(async (req) => getPlan(await loadGoal(String(req.params.id), req.user!.id))),
);

goals.patch(
  "/goals/:id/plan/:day/tasks/:task",
  requireAuth,
  h(async (req) => {
    const g = await loadGoal(String(req.params.id), req.user!.id);
    const { done } = parse(z.object({ done: z.boolean() }), req.body);
    const day = await setTaskDone(g.id, Number(req.params.day), String(req.params.task), done);
    if (!day) throw bad("Day not found");
    return { day };
  }),
);

// ---------------------------------------------------------------- JD mode

goals.post(
  "/jd",
  requireAuth,
  rateLimit(6, "jd_create"),
  upload.fields([
    { name: "jd", maxCount: 1 },
    { name: "resume", maxCount: 1 },
  ]),
  h(async (req) => {
    const b = parse(
      GoalBody.omit({ role_key: true, company_type: true }).extend({
        company: z.string().trim().min(1).max(100),
        company_type: z.enum(["startup", "service", "product", "top-tier"]).default("product"),
        jd_text: z.string().max(80_000).optional(),
        experience: z.enum(["fresher", "1-3", "3-5", "5+"]).optional(),
      }),
      req.body,
    );
    const files = (req.files ?? {}) as Record<string, Express.Multer.File[]>;
    let jdText: string;
    let removed = 0;
    if (files.jd?.[0]) {
      const d = await extractDocument(files.jd[0].buffer);
      jdText = d.text;
      removed = d.removedLines;
    } else if (b.jd_text?.trim()) {
      const s = sanitizeText(b.jd_text);
      jdText = s.text;
      removed = s.removedLines;
    } else throw bad("Upload the job description (PDF/DOCX/TXT) or paste its text");
    if (jdText.length < 80) throw bad("That job description is too short to analyse");

    const analysis = await analyzeJD(req.user!.id, b.company, jdText, removed);
    const resume = await readResume(files.resume?.[0], b.resume_text);
    const profile = resume ? await profileResume(req.user!.id, resume) : null;
    const gaps = gapAnalysis(analysis, profile);
    const jd = await one<{ id: string }>(
      `INSERT INTO job_descriptions (user_id, company, title, raw_text_enc, extracted, gap_analysis) VALUES ($1,$2,$3,$4,$5,$6) RETURNING id`,
      [req.user!.id, b.company, analysis.role_title.slice(0, 120), encrypt(jdText), JSON.stringify(analysis), JSON.stringify(gaps)],
    );
    await q(`UPDATE goals SET is_active = false WHERE user_id = $1`, [req.user!.id]);
    const g = await one<GoalRow>(
      `INSERT INTO goals (user_id, mode, role_key, experience, daily_hours, company_type, company_name, exam_date, jd_id, resume_enc, resume_profile)
       VALUES ($1,'jd',$10,$2,$3,$4,$5,$6,$7,$8,$9) RETURNING *, to_char(exam_date,'YYYY-MM-DD') AS exam_date`,
      [
        req.user!.id,
        b.experience ?? analysis.experience_level,
        b.daily_hours,
        b.company_type,
        b.company,
        b.exam_date || null,
        jd!.id,
        resume ? encrypt(resume) : null,
        profile ? JSON.stringify(profile) : null,
        inferRole(analysis.topic_importance, analysis.role_title),
      ],
    );
    return { goal: publicGoal(g!), jd: { id: jd!.id, company: b.company, analysis, gaps } };
  }),
);

goals.get(
  "/jd",
  requireAuth,
  h(async (req) => ({
    jds: await q(
      `SELECT j.id, j.company, j.title, j.created_at, g.id AS goal_id, g.placed_level FROM job_descriptions j LEFT JOIN goals g ON g.jd_id = j.id WHERE j.user_id = $1 ORDER BY j.created_at DESC`,
      [req.user!.id],
    ),
  })),
);

goals.get(
  "/jd/:id",
  requireAuth,
  h(async (req) => {
    const jd = await one(`SELECT id, company, title, extracted, gap_analysis, created_at FROM job_descriptions WHERE id = $1 AND user_id = $2`, [req.params.id, req.user!.id]);
    if (!jd) throw bad("Job description not found");
    return { jd };
  }),
);

goals.delete(
  "/jd/:id",
  requireAuth,
  h(async (req) => {
    // Cascades to the JD goal, its sessions, plan and progress.
    const r = await q(`DELETE FROM job_descriptions WHERE id = $1 AND user_id = $2 RETURNING id`, [req.params.id, req.user!.id]);
    if (!r.length) throw bad("Job description not found");
    return { ok: true };
  }),
);
