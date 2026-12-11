import { Router } from "express";
import bcrypt from "bcryptjs";
import { z } from "zod";
import { one, q } from "../db";
import { bad, h, HttpError, notFound, parse } from "../lib/http";
import { clearSessionCookie, requireAuth } from "../lib/auth";
import { rateLimit } from "../lib/ratelimit";
import { decrypt } from "../lib/crypto";
import { loadGoal } from "../services/goals";
import { dashboard } from "../services/dashboard";
import { renderProgressPdf } from "../services/pdf";
import { tryAI } from "../ai/client";
import { translateFields } from "../ai/tasks";
import { kv } from "../redis";
import { LANGUAGES, ROLES } from "../domain/catalog";

export const me = Router();
me.use(requireAuth);

me.get(
  "/goals/:id/dashboard",
  h(async (req) => dashboard(await loadGoal(String(req.params.id), req.user!.id))),
);

me.get(
  "/goals/:id/report.pdf",
  rateLimit(10, "pdf"),
  h(async (req, res) => {
    const g = await loadGoal(String(req.params.id), req.user!.id);
    const data = await dashboard(g);
    renderProgressPdf(res, data, { name: req.user!.name, goal: `${ROLES[g.role_key]?.label ?? g.role_key}${g.company_name ? " · " + g.company_name : ""}` });
  }),
);

// ------------------------------------------------ "report wrong answer" + feedback

me.post(
  "/questions/:id/flag",
  rateLimit(20, "flag"),
  h(async (req) => {
    const b = parse(z.object({ reason: z.enum(["wrong_answer", "unclear", "duplicate", "outdated", "offensive", "other"]), details: z.string().max(2000).default("") }), req.body);
    const exists = await one(`SELECT 1 FROM questions WHERE id = $1`, [req.params.id]);
    if (!exists) throw notFound();
    await q(`INSERT INTO question_flags (question_id, user_id, reason, details) VALUES ($1,$2,$3,$4)`, [req.params.id, req.user!.id, b.reason, b.details]);
    // Auto-quarantine a question after 3 independent wrong-answer reports until an admin reviews it.
    const n = await one<{ n: string }>(`SELECT count(DISTINCT user_id) n FROM question_flags WHERE question_id=$1 AND status='open' AND reason='wrong_answer'`, [req.params.id]);
    if (Number(n?.n) >= 3) await q(`UPDATE questions SET status='flagged' WHERE id=$1 AND status='approved'`, [req.params.id]);
    return { ok: true };
  }),
);

me.post(
  "/feedback",
  rateLimit(10, "feedback"),
  h(async (req) => {
    const b = parse(z.object({ kind: z.enum(["general", "bug", "feature", "evaluation"]).default("general"), message: z.string().trim().min(3).max(4000), context: z.record(z.string(), z.any()).default({}) }), req.body);
    await q(`INSERT INTO feedback (user_id, kind, message, context) VALUES ($1,$2,$3,$4)`, [req.user!.id, b.kind, b.message, JSON.stringify(b.context)]);
    return { ok: true };
  }),
);

// ------------------------------------------------ multilingual explanations

me.post(
  "/turns/:id/translate",
  rateLimit(15, "translate"),
  h(async (req) => {
    const { lang } = parse(z.object({ lang: z.string().max(5) }), req.body);
    const L = LANGUAGES.find((l) => l.code === lang);
    if (!L || lang === "en") throw bad("Unsupported language");
    const t = await one<{ id: string; question_id: string | null; evaluation: any }>(
      `SELECT t.id, t.question_id, t.evaluation FROM session_turns t JOIN sessions s ON s.id = t.session_id WHERE t.id = $1 AND s.user_id = $2`,
      [req.params.id, req.user!.id],
    );
    if (!t?.evaluation) throw notFound();
    const key = `tr:turn:${t.id}:${lang}`;
    const hit = await kv.get(key);
    if (hit) return { lang, fields: JSON.parse(hit), cached: true };

    const e = t.evaluation;
    const fields = [
      { key: "model_answer", text: e.model_answer },
      { key: "concept", text: e.explanation?.concept },
      { key: "why", text: e.explanation?.why },
      { key: "brute_force", text: e.explanation?.brute_force },
      { key: "optimal", text: e.explanation?.optimal },
      { key: "phrasing_tip", text: e.phrasing_tip },
      { key: "improvement", text: e.improvement },
      ...(e.explanation?.common_mistakes ?? []).map((m: string, i: number) => ({ key: `mistake_${i}`, text: m })),
      ...(e.explanation?.edge_cases ?? []).map((m: string, i: number) => ({ key: `edge_${i}`, text: m })),
    ].filter((f) => f.text);
    const out = await tryAI(() => translateFields({ userId: req.user!.id, lang, langLabel: L.label, fields }));
    if (!out) throw new HttpError(503, "Translation is unavailable right now — showing English.", "ai_unavailable");
    const map = Object.fromEntries(out.fields.map((f) => [f.key, f.text]));
    await kv.set(key, JSON.stringify(map), 30 * 86400);
    return { lang, fields: map, cached: false };
  }),
);

// ------------------------------------------------ privacy: export + delete-my-data

me.get(
  "/me/export",
  rateLimit(3, "export"),
  h(async (req, res) => {
    const uid = req.user!.id;
    const goals = await q(`SELECT * FROM goals WHERE user_id = $1`, [uid]);
    const data = {
      exported_at: new Date().toISOString(),
      user: await one(`SELECT id, email, name, role, language, created_at FROM users WHERE id = $1`, [uid]),
      goals: goals.map((g) => ({ ...g, resume_enc: undefined, resume_text: g.resume_enc ? decrypt(g.resume_enc) : null })),
      job_descriptions: (await q(`SELECT * FROM job_descriptions WHERE user_id = $1`, [uid])).map((j) => ({ ...j, raw_text_enc: undefined, text: decrypt(j.raw_text_enc) })),
      sessions: await q(`SELECT * FROM sessions WHERE user_id = $1`, [uid]),
      answers: await q(`SELECT t.* FROM session_turns t JOIN sessions s ON s.id = t.session_id WHERE s.user_id = $1`, [uid]),
      plan: await q(`SELECT p.* FROM plan_days p JOIN goals g ON g.id = p.goal_id WHERE g.user_id = $1`, [uid]),
      mastery: await q(`SELECT * FROM topic_mastery WHERE user_id = $1`, [uid]),
      study_log: await q(`SELECT * FROM study_log WHERE user_id = $1`, [uid]),
    };
    res.setHeader("Content-Disposition", `attachment; filename="interviewforge-my-data.json"`);
    res.json(data);
  }),
);

me.delete(
  "/me",
  rateLimit(3, "delete_me"),
  h(async (req, res) => {
    const b = parse(z.object({ confirm: z.literal("DELETE"), password: z.string().optional() }), req.body);
    const u = await one(`SELECT password_hash FROM users WHERE id = $1`, [req.user!.id]);
    if (u?.password_hash && !(b.password && (await bcrypt.compare(b.password, u.password_hash)))) throw new HttpError(401, "Password is incorrect", "bad_credentials");
    // ON DELETE CASCADE removes goals, JDs, resumes, sessions, answers, plans, mastery, logs; flags/feedback are anonymised.
    await q(`DELETE FROM users WHERE id = $1`, [req.user!.id]);
    clearSessionCookie(res);
    return { ok: true, deleted: true };
  }),
);
