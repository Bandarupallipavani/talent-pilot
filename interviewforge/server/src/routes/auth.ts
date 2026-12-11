import { Router } from "express";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import { z } from "zod";
import { OAuth2Client } from "google-auth-library";
import nodemailer from "nodemailer";
import { config } from "../config";
import { one, q } from "../db";
import { bad, h, HttpError, parse } from "../lib/http";
import { clearSessionCookie, requireAuth, setSessionCookie } from "../lib/auth";
import { randomToken, sha256 } from "../lib/crypto";
import { kv } from "../redis";

export const auth = Router();

const Email = z.string().trim().toLowerCase().email().max(200);
const Password = z.string().min(8, "Use at least 8 characters").max(200);

async function throttle(key: string, max: number, windowSec: number) {
  const n = await kv.incrBy(`auth:${key}`, 1, windowSec);
  if (n > Math.ceil(max * config.limits.multiplier)) throw new HttpError(429, "Too many attempts. Please wait a few minutes.", "throttled");
}

const publicUser = (u: any) => ({ id: u.id, email: u.email, name: u.name, role: u.role, college_id: u.college_id, language: u.language, tier: u.tier });

auth.post(
  "/signup",
  h(async (req, res) => {
    const b = parse(z.object({ email: Email, password: Password, name: z.string().trim().min(1).max(100), consent: z.literal(true, { message: "Please accept the AI-usage and privacy terms" }) }), req.body);
    await throttle(`signup:${req.ip}`, 10, 3600);
    if (await one(`SELECT 1 FROM users WHERE email = $1`, [b.email])) throw bad("An account with this email already exists. Try signing in.", "email_taken");
    const u = await one(`INSERT INTO users (email, name, password_hash, ai_consent_at) VALUES ($1,$2,$3, now()) RETURNING *`, [b.email, b.name, await bcrypt.hash(b.password, 11)]);
    setSessionCookie(res, u.id);
    return { user: publicUser(u) };
  }),
);

auth.post(
  "/login",
  h(async (req, res) => {
    const b = parse(z.object({ email: Email, password: z.string().min(1).max(200) }), req.body);
    await throttle(`login:${b.email}`, 10, 900);
    const u = await one(`SELECT * FROM users WHERE email = $1`, [b.email]);
    if (!u?.password_hash || !(await bcrypt.compare(b.password, u.password_hash))) throw new HttpError(401, "Incorrect email or password", "bad_credentials");
    await kv.del(`auth:login:${b.email}`);
    setSessionCookie(res, u.id);
    return { user: publicUser(u) };
  }),
);

const google = config.googleClientId ? new OAuth2Client(config.googleClientId) : null;
auth.post(
  "/google",
  h(async (req, res) => {
    if (!google) throw new HttpError(501, "Google sign-in is not configured on this server", "not_configured");
    const { credential, consent } = parse(z.object({ credential: z.string().min(10), consent: z.boolean().optional() }), req.body);
    const ticket = await google.verifyIdToken({ idToken: credential, audience: config.googleClientId }).catch(() => null);
    const p = ticket?.getPayload();
    if (!p?.email || !p.email_verified) throw new HttpError(401, "Google sign-in failed", "google_failed");
    let u = await one(`SELECT * FROM users WHERE google_sub = $1 OR email = $2 ORDER BY (google_sub = $1) DESC LIMIT 1`, [p.sub, p.email.toLowerCase()]);
    if (!u) {
      if (!consent) throw new HttpError(400, "Please accept the AI-usage and privacy terms to create an account", "consent_required");
      u = await one(`INSERT INTO users (email, name, google_sub, ai_consent_at) VALUES ($1,$2,$3, now()) RETURNING *`, [p.email.toLowerCase(), p.name ?? "", p.sub]);
    } else if (!u.google_sub) {
      u = await one(`UPDATE users SET google_sub = $2 WHERE id = $1 RETURNING *`, [u.id, p.sub]);
    }
    setSessionCookie(res, u.id);
    return { user: publicUser(u) };
  }),
);

/**
 * Single sign-on from TalentPilot (this app runs under TalentPilot's origin at /forge). TalentPilot signs a 60-second,
 * single-use HS256 token with the shared TALENTPILOT_SSO_SECRET; the browser posts it here (never in a URL).
 * An existing InterviewForge account with the same email is linked only when the person is signed in to it right now,
 * so an email address alone can never take over an account.
 */
auth.post(
  "/talentpilot",
  h(async (req, res) => {
    if (!config.talentpilotSsoSecret) throw new HttpError(501, "TalentPilot sign-in is not configured on this server", "not_configured");
    const b = parse(z.object({ token: z.string().min(20).max(4000), consent: z.boolean().optional() }), req.body);
    await throttle(`talentpilot:${req.ip}`, 30, 600);
    let claims: { sub?: string; email?: string; name?: string; jti?: string };
    try {
      claims = jwt.verify(b.token, config.talentpilotSsoSecret, { algorithms: ["HS256"], audience: "interviewforge", issuer: "talentpilot", maxAge: "90s" }) as typeof claims;
    } catch {
      throw new HttpError(401, "This sign-in has expired. Open the practice area from TalentPilot again.", "sso_invalid");
    }
    const email = Email.safeParse(claims.email);
    if (!claims.sub || !claims.jti || !email.success) throw new HttpError(401, "Invalid sign-in token", "sso_invalid");
    if ((await kv.incrBy(`sso:jti:${claims.jti}`, 1, 300)) > 1) throw new HttpError(401, "This sign-in token was already used", "sso_replayed");

    let u = await one(`SELECT * FROM users WHERE talentpilot_sub = $1`, [claims.sub]);
    if (!u) {
      const existing = await one(`SELECT * FROM users WHERE email = $1`, [email.data]);
      if (existing) {
        if (existing.talentpilot_sub || req.user?.id !== existing.id) {
          throw new HttpError(409, "An InterviewForge account already uses this email. Sign in to it once, then open the practice area from TalentPilot again to link the two.", "link_required");
        }
        // Linking connects this account to the student's TalentPilot identity: that needs their say-so too.
        if (!b.consent) throw new HttpError(400, "Confirm that you want to link this practice account to TalentPilot", "consent_required");
        u = await one(`UPDATE users SET talentpilot_sub = $2 WHERE id = $1 RETURNING *`, [existing.id, claims.sub]);
      } else {
        if (!b.consent) throw new HttpError(400, "Please accept the AI-usage and privacy terms to create your practice account", "consent_required");
        u = await one(`INSERT INTO users (email, name, talentpilot_sub, ai_consent_at) VALUES ($1,$2,$3, now()) RETURNING *`,
          [email.data, (claims.name ?? "").slice(0, 100), claims.sub]);
      }
    }
    setSessionCookie(res, u.id);
    return { user: publicUser(u) };
  }),
);

auth.post(
  "/logout",
  h(async (_req, res) => {
    clearSessionCookie(res);
    return { ok: true };
  }),
);

auth.get(
  "/me",
  h(async (req) => ({ user: req.user ? publicUser(req.user) : null, google_client_id: config.googleClientId || null })),
);

auth.patch(
  "/me",
  requireAuth,
  h(async (req) => {
    const b = parse(z.object({ name: z.string().trim().min(1).max(100).optional(), language: z.string().max(5).optional(), join_code: z.string().trim().max(40).optional(), batch: z.string().trim().max(60).optional() }), req.body);
    if (b.join_code) {
      const c = await one(`SELECT id FROM colleges WHERE join_code = $1`, [b.join_code.toUpperCase()]);
      if (!c) throw bad("That college code wasn't found", "bad_join_code");
      await q(`UPDATE users SET college_id = $2 WHERE id = $1`, [req.user!.id, c.id]);
    }
    const u = await one(
      `UPDATE users SET name = COALESCE($2, name), language = COALESCE($3, language), batch = COALESCE($4, batch) WHERE id = $1 RETURNING *`,
      [req.user!.id, b.name ?? null, b.language ?? null, b.batch ?? null],
    );
    return { user: publicUser(u) };
  }),
);

const mailer = config.smtpUrl ? nodemailer.createTransport(config.smtpUrl) : null;
auth.post(
  "/forgot",
  h(async (req) => {
    const { email } = parse(z.object({ email: Email }), req.body);
    await throttle(`forgot:${req.ip}`, 5, 3600);
    const u = await one(`SELECT id FROM users WHERE email = $1`, [email]);
    if (u) {
      const token = randomToken();
      await q(`INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES ($1,$2, now() + interval '1 hour')`, [sha256(token), u.id]);
      const link = `${config.appOrigin}/reset?token=${token}`;
      if (mailer) await mailer.sendMail({ from: config.mailFrom, to: email, subject: "Reset your InterviewForge password", text: `Reset your password (valid for 1 hour): ${link}` });
      else console.log(`[auth] password reset link for ${email}: ${link}`);
    }
    return { ok: true }; // same response whether or not the account exists
  }),
);

auth.post(
  "/reset",
  h(async (req, res) => {
    const b = parse(z.object({ token: z.string().min(10), password: Password }), req.body);
    const r = await one(`SELECT * FROM password_resets WHERE token_hash = $1 AND NOT used AND expires_at > now()`, [sha256(b.token)]);
    if (!r) throw bad("This reset link is invalid or has expired", "bad_token");
    await q(`UPDATE password_resets SET used = true WHERE token_hash = $1`, [r.token_hash]);
    await q(`UPDATE users SET password_hash = $2 WHERE id = $1`, [r.user_id, await bcrypt.hash(b.password, 11)]);
    setSessionCookie(res, r.user_id);
    return { ok: true };
  }),
);
