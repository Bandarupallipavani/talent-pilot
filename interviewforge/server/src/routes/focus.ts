/**
 * Focus mode support for TalentPilot's phone app.
 *
 * - POST /me/dsa-solves: the browser reports a DSA problem it just verified as solved (tests passed in Pyodide).
 * - GET  /internal/focus-progress: server-to-server, called by TalentPilot with a 60-second HS256 token signed with the
 *   shared TALENTPILOT_SSO_SECRET (audience "interviewforge-internal"). Returns today's plan tasks and DSA solves for the
 *   InterviewForge account linked to that TalentPilot user. Read-only apart from the plan's normal re-planning.
 */
import { Router } from "express";
import jwt from "jsonwebtoken";
import { z } from "zod";
import { one, q } from "../db";
import { config } from "../config";
import { h, HttpError, parse } from "../lib/http";
import { requireAuth } from "../lib/auth";
import { rateLimit } from "../lib/ratelimit";
import type { GoalRow } from "../services/goals";
import { getPlan } from "../services/plan";

export const focus = Router();

const Day = z.string().regex(/^\d{4}-\d{2}-\d{2}$/);
const ProblemId = z.string().regex(/^[A-Za-z0-9_.:-]{1,80}$/);

/** A browser-local date is accepted only within a day of the server's UTC date (time zones span roughly ±14h). */
function plausibleDay(day: string): boolean {
  const t = Date.parse(`${day}T00:00:00Z`);
  if (Number.isNaN(t)) return false;
  return Math.abs(t - Date.parse(new Date().toISOString().slice(0, 10) + "T00:00:00Z")) <= 86_400_000;
}

focus.post(
  "/me/dsa-solves",
  requireAuth,
  rateLimit(120, "dsa-solve"),
  h(async (req) => {
    const b = parse(z.object({ problem_id: ProblemId, day: Day }), req.body);
    if (!plausibleDay(b.day)) throw new HttpError(400, "That date is out of range", "bad_day");
    await q(`INSERT INTO dsa_solves (user_id, problem_id, day) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING`, [req.user!.id, b.problem_id, b.day]);
    const r = await one<{ n: number }>(`SELECT count(*)::int AS n FROM dsa_solves WHERE user_id = $1 AND day = $2`, [req.user!.id, b.day]);
    return { ok: true, solved_today: r?.n ?? 0 };
  }),
);

focus.get(
  "/internal/focus-progress",
  h(async (req) => {
    if (!config.talentpilotSsoSecret) throw new HttpError(501, "TalentPilot integration is not configured", "not_configured");
    const auth = req.get("authorization") ?? "";
    let claims: { sub?: string };
    try {
      claims = jwt.verify(auth.replace(/^Bearer\s+/i, ""), config.talentpilotSsoSecret, {
        algorithms: ["HS256"], audience: "interviewforge-internal", issuer: "talentpilot", maxAge: "90s",
      }) as typeof claims;
    } catch {
      throw new HttpError(401, "Invalid service token", "unauthorized");
    }
    const day = Day.safeParse(req.query.day);
    if (!claims.sub || !day.success) throw new HttpError(400, "sub and day are required", "bad_request");

    const u = await one<{ id: string }>(`SELECT id FROM users WHERE talentpilot_sub = $1`, [claims.sub]);
    if (!u) return { linked: false };

    const solved = await q<{ problem_id: string }>(`SELECT problem_id FROM dsa_solves WHERE user_id = $1 AND day = $2 ORDER BY solved_at`, [u.id, day.data]);
    const log = await one<{ seconds: number; questions: number }>(
      `SELECT seconds, questions FROM study_log WHERE user_id = $1 AND day = current_date`, [u.id]);
    const g = await one<GoalRow>(
      `SELECT *, to_char(exam_date, 'YYYY-MM-DD') AS exam_date FROM goals WHERE user_id = $1 AND is_active ORDER BY created_at DESC LIMIT 1`, [u.id]);

    let plan: null | { date: string; tasks: { title: string; type: string; minutes: number; done: boolean }[] } = null;
    if (g) {
      const p = await getPlan(g);
      if (p.today) plan = { date: p.today.date, tasks: p.today.tasks.map((t) => ({ title: t.title, type: t.type, minutes: t.minutes, done: t.done })) };
    }
    return {
      linked: true,
      has_goal: Boolean(g),
      plan, // null = no plan day for today (no goal, or the plan doesn't cover today)
      dsa_solved: solved.length,
      dsa_problem_ids: solved.map((s) => s.problem_id).slice(0, 50),
      study_seconds: log?.seconds ?? 0,
      questions_answered: log?.questions ?? 0,
    };
  }),
);
