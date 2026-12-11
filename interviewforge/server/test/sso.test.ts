/** Single sign-on from TalentPilot: token checks, consent, replay protection and safe account linking. */
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import jwt from "jsonwebtoken";
import type { AddressInfo } from "node:net";
import type { Server } from "node:http";
import { randomUUID } from "node:crypto";

const SECRET = "sso-test-secret-sso-test-secret-0123456789";
process.env.TALENTPILOT_SSO_SECRET = SECRET;
process.env.COOKIE_PATH = "/forge";
process.env.RATE_LIMIT_MULTIPLIER = "1000";

const { createApp } = await import("../src/app");
const { migrate } = await import("../src/db");

let dbOk = true;
try {
  await migrate();
} catch {
  dbOk = false;
}

let server: Server;
let base = "";
const token = (claims: Record<string, unknown>, opts: jwt.SignOptions = {}) =>
  jwt.sign({ jti: randomUUID(), ...claims }, SECRET, { algorithm: "HS256", audience: "interviewforge", issuer: "talentpilot", expiresIn: 60, ...opts });

async function post(path: string, body: unknown, cookie = "") {
  const res = await fetch(base + "/api" + path, {
    method: "POST",
    headers: { "content-type": "application/json", "x-requested-with": "interviewforge", ...(cookie ? { cookie } : {}) },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: (await res.json()) as any, cookie: res.headers.get("set-cookie") ?? "" };
}

describe.runIf(dbOk)("TalentPilot single sign-on", () => {
  const email = `sso-${Date.now()}@test.local`;
  const sub = randomUUID();

  beforeAll(() => {
    server = createApp().listen(0);
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  });
  afterAll(() => server?.close());

  it("creates an account only with consent, scopes the cookie to /forge, and rejects replays", async () => {
    expect((await post("/auth/talentpilot", { token: token({ sub, email, name: "SSO Student" }) })).body.code).toBe("consent_required");
    const t = token({ sub, email, name: "SSO Student" });
    const ok = await post("/auth/talentpilot", { token: t, consent: true });
    expect(ok.status).toBe(200);
    expect(ok.body.user.email).toBe(email);
    expect(ok.cookie).toMatch(/if_session=.*Path=\/forge/);
    expect((await post("/auth/talentpilot", { token: t, consent: true })).body.code).toBe("sso_replayed");
    // the same TalentPilot user signs straight in next time, no consent prompt
    expect((await post("/auth/talentpilot", { token: token({ sub, email }) })).status).toBe(200);
  });

  it("rejects expired, forged and wrong-audience tokens", async () => {
    const expired = token({ sub, email }, { expiresIn: -10 });
    expect((await post("/auth/talentpilot", { token: expired })).body.code).toBe("sso_invalid");
    const forged = jwt.sign({ sub, email, jti: randomUUID() }, "not-the-secret-not-the-secret-123", { audience: "interviewforge", issuer: "talentpilot" });
    expect((await post("/auth/talentpilot", { token: forged })).body.code).toBe("sso_invalid");
    expect((await post("/auth/talentpilot", { token: token({ sub, email }, { audience: "other" }) })).body.code).toBe("sso_invalid");
  });

  it("links an existing InterviewForge account only while signed in to it", async () => {
    const owned = `owned-${Date.now()}@test.local`;
    const signup = await post("/auth/signup", { email: owned, password: "Owned#Pass2026", name: "Owner", consent: true });
    expect(signup.status).toBe(200);
    const tpSub = randomUUID();
    // Same email from TalentPilot, but not signed in to the InterviewForge account: refused.
    expect((await post("/auth/talentpilot", { token: token({ sub: tpSub, email: owned }), consent: true })).body.code).toBe("link_required");
    // Signed in to it: linked.
    const session = signup.cookie.split(";")[0];
    expect((await post("/auth/talentpilot", { token: token({ sub: tpSub, email: owned }) }, session)).body.code).toBe("consent_required");
    const linked = await post("/auth/talentpilot", { token: token({ sub: tpSub, email: owned }), consent: true }, session);
    expect(linked.status).toBe(200);
    expect(linked.body.user.email).toBe(owned);
    // A different TalentPilot user with that email can't take it over afterwards.
    expect((await post("/auth/talentpilot", { token: token({ sub: randomUUID(), email: owned }), consent: true })).body.code).toBe("link_required");
  });
});
