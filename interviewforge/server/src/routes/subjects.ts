import { Router } from "express";
import { z } from "zod";
import { one, q } from "../db";
import { h, parse } from "../lib/http";
import { requireAuth } from "../lib/auth";
import { rateLimit } from "../lib/ratelimit";
import { SUBJECTS } from "../domain/catalog";
import { SUBJECT_PASS_MARK } from "../services/engine";
import { logActivity } from "../services/mastery";
import { activeGoal } from "../services/goals";

/** Stand-alone subject tests (catalog + per-user stats) and the typing test. */
export const subjects = Router();
subjects.use(requireAuth);

subjects.get(
  "/subjects",
  h(async (req) => {
    const counts = await q<{ round_key: string; topic: string; n: string }>(
      `SELECT round_key, topic, count(*) n FROM questions WHERE status='approved' AND qtype='mcq' GROUP BY 1,2`,
    );
    const avail = new Map(counts.map((c) => [`${c.round_key}|${c.topic}`, Number(c.n)]));
    const stats = await q<{ subject_key: string; attempts: string; best: number | null; last: number | null; last_at: string | null; active_id: string | null }>(
      `SELECT subject_key, count(*) FILTER (WHERE status IN ('completed','expired')) attempts,
              max(score)::float best,
              (array_agg(score::float ORDER BY ended_at DESC NULLS LAST) FILTER (WHERE status IN ('completed','expired')))[1] last,
              max(ended_at) last_at,
              (array_agg(id ORDER BY started_at DESC) FILTER (WHERE status='active'))[1] active_id
         FROM sessions WHERE user_id=$1 AND kind='subject' GROUP BY subject_key`,
      [req.user!.id],
    );
    const byKey = new Map(stats.map((s) => [s.subject_key, s]));
    const typing = await one<{ best: number | null; last: number | null; attempts: string }>(
      `SELECT max(net_wpm)::float best, (array_agg(net_wpm::float ORDER BY created_at DESC))[1] last, count(*) attempts FROM typing_results WHERE user_id=$1`,
      [req.user!.id],
    );
    return {
      pass_mark: SUBJECT_PASS_MARK,
      subjects: Object.values(SUBJECTS).map((s) => {
        const st = byKey.get(s.key);
        return {
          key: s.key,
          label: s.label,
          group: s.group,
          questions: s.count,
          minutes: s.timeLimitMin,
          available: s.topics.reduce((n, t) => n + (avail.get(`${s.round}|${t}`) ?? 0), 0),
          attempts: Number(st?.attempts ?? 0),
          best: st?.best ?? null,
          last: st?.last ?? null,
          last_at: st?.last_at ?? null,
          active_session: st?.active_id ?? null,
        };
      }),
      typing: { best: typing?.best ?? null, last: typing?.last ?? null, attempts: Number(typing?.attempts ?? 0) },
    };
  }),
);

subjects.post(
  "/typing",
  rateLimit(20, "typing"),
  h(async (req) => {
    const b = parse(
      z.object({
        passage_id: z.string().max(40),
        seconds: z.number().int().min(10).max(900),
        typed_chars: z.number().int().min(0).max(20_000),
        correct_chars: z.number().int().min(0).max(20_000),
        errors: z.number().int().min(0).max(20_000),
      }),
      req.body,
    );
    // Standard definitions: a "word" is 5 characters; net WPM subtracts uncorrected errors per minute.
    const minutes = b.seconds / 60;
    const correct = Math.min(b.correct_chars, b.typed_chars);
    const gross = b.typed_chars / 5 / minutes;
    const net = Math.max(0, gross - b.errors / minutes);
    const accuracy = b.typed_chars ? (correct / b.typed_chars) * 100 : 0;
    if (gross > 250) return { saved: false, reason: "That speed isn't plausible for manual typing, so it wasn't recorded." };
    const row = await one(
      `INSERT INTO typing_results (user_id, passage_id, seconds, gross_wpm, net_wpm, accuracy, errors) VALUES ($1,$2,$3,$4,$5,$6,$7)
       RETURNING id, passage_id, seconds, gross_wpm::float, net_wpm::float, accuracy::float, errors, created_at`,
      [req.user!.id, b.passage_id, b.seconds, gross.toFixed(1), net.toFixed(1), accuracy.toFixed(2), b.errors],
    );
    const g = await activeGoal(req.user!.id).catch(() => null);
    if (g) await logActivity(req.user!.id, g.id, b.seconds, 0);
    return { saved: true, result: row };
  }),
);

subjects.get(
  "/typing",
  h(async (req) => ({
    results: await q(
      `SELECT id, passage_id, seconds, gross_wpm::float, net_wpm::float, accuracy::float, errors, created_at FROM typing_results WHERE user_id=$1 ORDER BY created_at DESC LIMIT 30`,
      [req.user!.id],
    ),
  })),
);
