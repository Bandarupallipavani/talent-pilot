/** Focus-mode support: server-side DSA solve log and the signed TalentPilot progress endpoint. */
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import jwt from "jsonwebtoken";
import type { AddressInfo } from "node:net";
import type { Server } from "node:http";
import { randomUUID } from "node:crypto";

const SECRET = "focus-test-secret-focus-test-secret-012345";
process.env.TALENTPILOT_SSO_SECRET = SECRET;
process.env.RATE_LIMIT_MULTIPLIER = "1000";

const { createApp } = await import("../src/app");
const { migrate, q } = await import("../src/db");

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
const utcDay = () => new Date().toISOString().slice(0, 10);

async function call(method: string, path: string, body?: unknown, headers: Record<string, string> = {}) {
  const res = await fetch(base + "/api" + path, {
    method,
    headers: { "content-type": "application/json", "x-requested-with": "interviewforge", ...headers },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return { status: res.status, body: (await res.json()) as any, cookie: res.headers.get("set-cookie") ?? "" };
}

describe.runIf(dbOk)("focus mode progress", () => {
  const email = `focus-${Date.now()}@test.local`;
  const sub = randomUUID();
  let cookie = "";

  beforeAll(async () => {
    server = createApp().listen(0);
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
    const r = await call("POST", "/auth/talentpilot", { token: sso({ sub, email, name: "Focus Student" }), consent: true });
    expect(r.status).toBe(200);
    cookie = r.cookie.split(";")[0];
  });
  afterAll(async () => {
    await q(`DELETE FROM users WHERE email LIKE 'focus-%@test.local'`);
    server?.close();
  });

  it("records solves once per problem per day and rejects bad input", async () => {
    const day = utcDay();
    expect((await call("POST", "/me/dsa-solves", { problem_id: "arrays-0001", day })).status).toBe(401);
    expect((await call("POST", "/me/dsa-solves", { problem_id: "arrays-0001", day }, { cookie })).body.solved_today).toBe(1);
    expect((await call("POST", "/me/dsa-solves", { problem_id: "arrays-0001", day }, { cookie })).body.solved_today).toBe(1);
    expect((await call("POST", "/me/dsa-solves", { problem_id: "graphs-0002", day }, { cookie })).body.solved_today).toBe(2);
    expect((await call("POST", "/me/dsa-solves", { problem_id: "x", day: "2001-01-01" }, { cookie })).status).toBe(400);
    expect((await call("POST", "/me/dsa-solves", { problem_id: "../etc", day }, { cookie })).status).toBe(400);
  });

  it("reports progress only to a valid service token", async () => {
    const day = utcDay();
    const ok = await call("GET", `/internal/focus-progress?day=${day}`, undefined, { authorization: `Bearer ${svc(sub)}` });
    expect(ok.status).toBe(200);
    expect(ok.body).toMatchObject({ linked: true, has_goal: false, plan: null, dsa_solved: 2 });
    expect(ok.body.dsa_problem_ids).toEqual(["arrays-0001", "graphs-0002"]);

    const unknown = await call("GET", `/internal/focus-progress?day=${day}`, undefined, { authorization: `Bearer ${svc(randomUUID())}` });
    expect(unknown.body).toEqual({ linked: false });

    for (const bad of [svc(sub, {}, "wrong-secret-wrong-secret-wrong-secret"), svc(sub, { expiresIn: -5 }), sso({ sub, email })]) {
      expect((await call("GET", `/internal/focus-progress?day=${day}`, undefined, { authorization: `Bearer ${bad}` })).status).toBe(401);
    }
    // the student's own browser session is not enough
    expect((await call("GET", `/internal/focus-progress?day=${day}`, undefined, { cookie })).status).toBe(401);
  });
});
