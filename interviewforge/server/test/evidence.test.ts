/** The signed TalentPilot endpoint that lists completed, scored assessments for skill badges. */
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import jwt from "jsonwebtoken";
import type { AddressInfo } from "node:net";
import type { Server } from "node:http";
import { randomUUID } from "node:crypto";

const SECRET = "evidence-test-secret-evidence-test-secret-0";
process.env.TALENTPILOT_SSO_SECRET = SECRET;
process.env.RATE_LIMIT_MULTIPLIER = "1000";

const { createApp } = await import("../src/app");
const { migrate, one, q } = await import("../src/db");

let dbOk = true;
try {
  await migrate();
} catch {
  dbOk = false;
}

let server: Server;
let base = "";
const sso = (claims: Record<string, unknown>) =>
  jwt.sign({ jti: randomUUID(), ...claims }, SECRET, { algorithm: "HS256", audience: "interviewforge", issuer: "talentpilot", expiresIn: 60 });
const svc = (sub: string, opts: jwt.SignOptions = {}, secret = SECRET) =>
  jwt.sign({ sub }, secret, { algorithm: "HS256", audience: "interviewforge-internal", issuer: "talentpilot", expiresIn: 60, ...opts });

async function call(path: string, headers: Record<string, string> = {}, init: { method?: string; body?: unknown } = {}) {
  const res = await fetch(base + "/api" + path, {
    method: init.method ?? "GET",
    headers: { "content-type": "application/json", "x-requested-with": "interviewforge", ...headers },
    body: init.body === undefined ? undefined : JSON.stringify(init.body),
  });
  return { status: res.status, body: (await res.json()) as any };
}

describe.runIf(dbOk)("skill evidence for TalentPilot", () => {
  const email = `evidence-${Date.now()}@test.local`;
  const sub = randomUUID();
  const ids: Record<string, string> = {};

  beforeAll(async () => {
    server = createApp().listen(0);
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
    const r = await call("/auth/talentpilot", {}, { method: "POST", body: { token: sso({ sub, email, name: "Evidence Student" }), consent: true } });
    expect(r.status).toBe(200);
    const u = (await one<{ id: string }>(`SELECT id FROM users WHERE talentpilot_sub = $1`, [sub]))!;
    const g = (await one<{ id: string }>(
      `INSERT INTO goals (user_id, mode, role_key, experience, daily_hours, company_type) VALUES ($1,'role','fullstack','fresher',2,'service') RETURNING id`, [u.id]))!;
    const report = { kind: "subject", level_label: "Basic", passed: true, pass_mark: 70, ai_used: false, subject: { key: "linux", label: "Linux & Shell" },
      topics: [{ topic: "Linux & Shell", score: 80, n: 10 }] };
    const add = async (name: string, kind: string, status: string, assessed: boolean, score: number | null) => {
      const s = await one<{ id: string }>(
        `INSERT INTO sessions (user_id, goal_id, kind, round_key, level, assessed, status, time_limit_sec, ended_at, score, verdict, report, integrity, subject_key)
         VALUES ($1,$2,$3,'technical_mcq',1,$4,$5,900, now(), $6,'Placed at Basic',$7,'{"tab_switches": 2, "paste_blocked": 1}','linux') RETURNING id`,
        [u.id, g.id, kind, assessed, status, score, report]);
      ids[name] = s!.id;
    };
    await add("done", "subject", "completed", true, 80);
    await add("practice", "practice", "completed", false, 90);
    await add("active", "subject", "active", true, null);
    await add("expired", "subject", "expired", true, 10);
    await q(`INSERT INTO session_turns (session_id, idx, round_key, kind, topic, difficulty, prompt) VALUES ($1,0,'technical_mcq','main','Linux & Shell',1,'Q1'), ($1,1,'technical_mcq','main','Linux & Shell',1,'Q2')`, [ids.done]);
  });
  afterAll(async () => {
    await q(`DELETE FROM users WHERE email LIKE 'evidence-%@test.local'`);
    server?.close();
  });

  it("returns only completed, assessed, scored sessions of the linked account", async () => {
    const r = await call("/internal/evidence", { authorization: `Bearer ${svc(sub)}` });
    expect(r.status).toBe(200);
    expect(r.body.linked).toBe(true);
    expect(r.body.sessions.map((s: any) => s.id)).toEqual([ids.done]);
    expect(r.body.sessions[0]).toMatchObject({
      kind: "subject", subject_label: "Linux & Shell", level_label: "Basic", score: 80, pass_mark: 70, passed: true, ai_used: false,
      time_limit_sec: 900, questions: 2, tab_switches: 2, paste_blocked: 1, topics: [{ topic: "Linux & Shell", score: 80, n: 10 }],
    });
  });

  it("filters by session id and validates it", async () => {
    const auth = { authorization: `Bearer ${svc(sub)}` };
    expect((await call(`/internal/evidence?session_id=${ids.done}`, auth)).body.sessions).toHaveLength(1);
    expect((await call(`/internal/evidence?session_id=${ids.practice}`, auth)).body.sessions).toHaveLength(0);
    expect((await call(`/internal/evidence?session_id=not-a-uuid`, auth)).status).toBe(400);
  });

  it("says unlinked for an unknown user, and rejects anything but a valid service token", async () => {
    expect((await call("/internal/evidence", { authorization: `Bearer ${svc(randomUUID())}` })).body).toEqual({ linked: false, sessions: [] });
    for (const bad of [svc(sub, {}, "wrong-secret-wrong-secret-wrong-secret"), svc(sub, { expiresIn: -5 }), sso({ sub, email })]) {
      expect((await call("/internal/evidence", { authorization: `Bearer ${bad}` })).status).toBe(401);
    }
    expect((await call("/internal/evidence")).status).toBe(401);
  });
});
