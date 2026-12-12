/**
 * Server-to-server data for TalentPilot.
 *
 * GET /internal/evidence[?session_id=<uuid>]: the completed, scored assessments of the InterviewForge account linked to a
 * TalentPilot user, so TalentPilot can issue signed skill badges from them. Authenticated with a 60-second HS256 token
 * signed with the shared TALENTPILOT_SSO_SECRET (audience "interviewforge-internal"), like /internal/focus-progress.
 * Read-only. Practice (unassessed), abandoned and expired sessions are never returned.
 */
import { Router } from "express";
import jwt from "jsonwebtoken";
import { z } from "zod";
import { one, q } from "../db";
import { config } from "../config";
import { h, HttpError } from "../lib/http";

export const integration = Router();

function serviceSubject(authorization: string | undefined): string {
  if (!config.talentpilotSsoSecret) throw new HttpError(501, "TalentPilot integration is not configured", "not_configured");
  let claims: { sub?: string };
  try {
    claims = jwt.verify((authorization ?? "").replace(/^Bearer\s+/i, ""), config.talentpilotSsoSecret, {
      algorithms: ["HS256"], audience: "interviewforge-internal", issuer: "talentpilot", maxAge: "90s",
    }) as typeof claims;
  } catch {
    throw new HttpError(401, "Invalid service token", "unauthorized");
  }
  if (!claims.sub) throw new HttpError(400, "sub is required", "bad_request");
  return claims.sub;
}

integration.get(
  "/internal/evidence",
  h(async (req) => {
    const sub = serviceSubject(req.get("authorization"));
    const sid = z.string().uuid().optional().safeParse(req.query.session_id || undefined);
    if (!sid.success) throw new HttpError(400, "session_id must be a UUID", "bad_request");

    const u = await one<{ id: string }>(`SELECT id FROM users WHERE talentpilot_sub = $1`, [sub]);
    if (!u) return { linked: false, sessions: [] };

    const rows = await q(
      `SELECT s.id, s.kind, s.round_key, s.subject_key, s.level, s.score::float AS score, s.verdict, s.time_limit_sec,
              s.started_at, s.ended_at, s.integrity, s.report,
              (SELECT count(*)::int FROM session_turns t WHERE t.session_id = s.id AND t.parent_turn_id IS NULL) AS questions
         FROM sessions s
        WHERE s.user_id = $1 AND s.status = 'completed' AND s.assessed AND s.score IS NOT NULL
          AND s.kind IN ('subject', 'diagnostic', 'round') AND ($2::uuid IS NULL OR s.id = $2::uuid)
        ORDER BY s.ended_at DESC NULLS LAST
        LIMIT 100`,
      [u.id, sid.data ?? null],
    );
    return {
      linked: true,
      sessions: rows.map((s: any) => {
        const r = s.report ?? {};
        return {
          id: s.id,
          kind: s.kind,
          round_key: s.round_key,
          subject_key: s.subject_key,
          subject_label: r.subject?.label ?? null,
          level: s.level,
          level_label: r.level_label ?? null,
          score: s.score,
          pass_mark: r.pass_mark ?? null,
          passed: typeof r.passed === "boolean" ? r.passed : null,
          verdict: s.verdict,
          ai_used: Boolean(r.ai_used),
          time_limit_sec: s.time_limit_sec,
          questions: s.questions,
          tab_switches: Number(s.integrity?.tab_switches ?? 0),
          paste_blocked: Number(s.integrity?.paste_blocked ?? 0),
          topics: Array.isArray(r.topics) ? r.topics.slice(0, 8).map((t: any) => ({ topic: String(t.topic), score: Number(t.score), n: Number(t.n) })) : [],
          started_at: s.started_at,
          ended_at: s.ended_at,
        };
      }),
    };
  }),
);
