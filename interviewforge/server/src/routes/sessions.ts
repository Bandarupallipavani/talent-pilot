import { Router } from "express";
import { z } from "zod";
import { q } from "../db";
import { h, parse } from "../lib/http";
import { requireAuth } from "../lib/auth";
import { rateLimit } from "../lib/ratelimit";
import { abandonSession, answerTurn, recordIntegrity, runSamples, saveDraft, sessionView, startSession } from "../services/engine";

export const sessions = Router();
sessions.use(requireAuth);

sessions.post(
  "/sessions",
  rateLimit(20, "session_start"),
  h(async (req) => {
    const b = parse(
      z.object({
        goalId: z.string().uuid(),
        kind: z.enum(["diagnostic", "round", "practice", "final_mock", "subject"]),
        subjectKey: z.string().max(40).optional(),
        roundKey: z.enum(["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr", "final_mock"]).optional(),
        level: z.number().int().min(1).max(4).optional(),
      }),
      req.body,
    );
    return startSession(req.user!, b);
  }),
);

sessions.get(
  "/sessions",
  h(async (req) => {
    const goalId = String(req.query.goalId ?? "");
    return {
      sessions: await q(
        `SELECT id, kind, round_key, subject_key, level, assessed, status, score, verdict, started_at, ended_at FROM sessions
          WHERE user_id = $1 AND ($2 = '' OR goal_id::text = $2) ORDER BY started_at DESC LIMIT 100`,
        [req.user!.id, goalId],
      ),
    };
  }),
);

sessions.get(
  "/sessions/:id",
  h(async (req) => sessionView(String(req.params.id), req.user!.id)),
);

sessions.post(
  "/sessions/:id/answer",
  rateLimit(30, "answer"),
  h(async (req) => {
    const b = parse(
      z.object({
        turnId: z.string().uuid(),
        answer: z.string().max(20_000).optional(),
        choice: z.number().int().min(0).max(9).nullable().optional(),
        confidence: z.enum(["sure", "unsure", "guess"]).optional(),
        language: z.enum(["javascript", "python"]).optional(),
        mode: z.enum(["text", "voice"]).optional(),
        skipped: z.boolean().optional(),
      }),
      req.body,
    );
    return answerTurn(req.user!, String(req.params.id), b);
  }),
);

sessions.post(
  "/sessions/:id/run",
  rateLimit(20, "run"),
  h(async (req) => {
    const b = parse(z.object({ turnId: z.string().uuid(), code: z.string().max(50_000), language: z.enum(["javascript", "python"]) }), req.body);
    return runSamples(req.user!.id, String(req.params.id), b.turnId, b.code, b.language);
  }),
);

sessions.put(
  "/sessions/:id/draft",
  rateLimit(120, "draft"),
  h(async (req) => {
    const b = parse(z.object({ turnId: z.string().uuid(), draft: z.string().max(20_000) }), req.body);
    await saveDraft(req.user!.id, String(req.params.id), b.turnId, b.draft);
    return { ok: true };
  }),
);

sessions.post(
  "/sessions/:id/integrity",
  h(async (req) => {
    const b = parse(z.object({ event: z.enum(["tab_switch", "paste_blocked"]) }), req.body);
    await recordIntegrity(req.user!.id, String(req.params.id), b.event);
    return { ok: true };
  }),
);

sessions.post(
  "/sessions/:id/end",
  h(async (req) => ({ session: await abandonSession(req.user!.id, String(req.params.id)) })),
);
