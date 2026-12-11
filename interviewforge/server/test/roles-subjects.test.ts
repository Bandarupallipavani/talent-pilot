/**
 * New roles, stand-alone subject tests and the typing test, end to end (AI disabled).
 */
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import type { AddressInfo } from "node:net";
import type { Server } from "node:http";

process.env.ANTHROPIC_API_KEY = "";
process.env.ANTHROPIC_AUTH_TOKEN = "";
process.env.FREE_DAILY_QUESTIONS = "500";
process.env.RATE_LIMIT_MULTIPLIER = "1000";

const { createApp } = await import("../src/app");
const { migrate, one, pool, q } = await import("../src/db");
const { ROLES, SUBJECTS, roundsFor } = await import("../src/domain/catalog");
const { inferRole } = await import("../src/services/jd");

let dbOk = true;
try {
  await migrate();
} catch {
  dbOk = false;
}

let server: Server;
let base = "";
let cookie = "";
async function api(method: string, path: string, body?: unknown) {
  const res = await fetch(base + "/api" + path, {
    method,
    headers: { "content-type": "application/json", "x-requested-with": "interviewforge", ...(cookie ? { cookie } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  const set = res.headers.get("set-cookie");
  if (set) cookie = set.split(";")[0];
  return { status: res.status, body: (res.headers.get("content-type") ?? "").includes("json") ? await res.json() : null } as { status: number; body: any };
}
async function answer(sid: string, turn: any, correct: boolean) {
  if (turn.qtype === "mcq") {
    const row = await one<{ correct_answer: string }>(`SELECT correct_answer FROM questions WHERE id=$1`, [turn.question.id]);
    const right = Number(row!.correct_answer);
    return api("POST", `/sessions/${sid}/answer`, { turnId: turn.id, choice: correct ? right : (right + 1) % turn.question.options.length });
  }
  const row = turn.question ? await one<{ correct_answer: string }>(`SELECT correct_answer FROM questions WHERE id=$1`, [turn.question.id]) : null;
  return api("POST", `/sessions/${sid}/answer`, { turnId: turn.id, answer: correct && row ? row.correct_answer : "Not sure." });
}

describe("role catalog", () => {
  it("has ten roles; system design only for 3+ years and only where the role has it", () => {
    expect(Object.keys(ROLES).length).toBe(10);
    expect(roundsFor("data_analyst", "5+")).not.toContain("system_design");
    expect(roundsFor("devops", "3-5")).toContain("system_design");
    expect(roundsFor("devops", "fresher")).not.toContain("system_design");
  });
  it("infers the role from JD topics", () => {
    expect(inferRole({ "Statistics & Probability": 5, "Excel & Spreadsheets": 4, "Data Visualization & BI": 4, "Databases & SQL": 3 }, "Data Analyst")).toBe("data_analyst");
    expect(inferRole({ "Docker & Kubernetes": 5, "Cloud (AWS)": 5, "Linux & Shell": 3, "Git & CI/CD": 4 }, "Site Reliability Engineer")).toBe("devops");
    expect(inferRole({ Java: 5, "Spring Boot": 5, OOP: 3, "Databases & SQL": 3 }, "Software Engineer")).toBe("java");
    expect(inferRole({ "GenAI Scenarios": 5, "NLP Scenarios": 3, Python: 4, "Deep Learning": 2 }, "GenAI Engineer")).toBe("ai_engineer");
    expect(inferRole({ "Machine Learning": 5, "Statistics & Probability": 4, "Python for Data": 4, "ML Scenarios": 2 }, "Data Scientist")).toBe("data_science");
  });
  it("seeds situation-based questions for every scenario topic a role uses", async () => {
    const { LEGACY_QUESTIONS } = await import("../src/seed/legacy");
    const have = new Set(LEGACY_QUESTIONS.map((x) => `${x.round_key}|${x.topic}`));
    for (const t of ["ML Scenarios", "Deep Learning Scenarios", "NLP Scenarios", "GenAI Scenarios", "Full Stack Scenarios"]) expect(have.has(`technical_interview|${t}`), t).toBe(true);
    for (const t of ["GenAI System Design", "Full Stack Design", "ML System Design"]) expect(have.has(`system_design|${t}`), t).toBe(true);
    for (const role of Object.values(ROLES)) for (const r of ["system_design", "technical_interview"] as const)
      for (const t of role.topics[r] ?? []) expect(have.has(`${r}|${t}`), `${role.key} ${r} ${t}`).toBe(true);
    const ids = LEGACY_QUESTIONS.map((x) => x.external_id);
    expect(new Set(ids).size).toBe(ids.length);
  });
});

describe.runIf(dbOk)("data analyst track + subject tests + typing (AI disabled)", () => {
  const email = `e2e-subj-${Date.now()}@test.local`;
  let goalId = "";

  beforeAll(async () => {
    server = createApp().listen(0);
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
    await api("POST", "/auth/signup", { email, password: "password123", name: "Subject Tester", consent: true });
  });
  afterAll(async () => {
    await q(`DELETE FROM users WHERE email LIKE 'e2e-subj-%@test.local' OR email LIKE 'role-ai-%@test.local'`);
    server?.close();
    await pool.end();
  });

  it("onboards as a Data Analyst and the diagnostic serves analyst topics", async () => {
    const g = await api("POST", "/goals", { role_key: "data_analyst", experience: "fresher", daily_hours: 2, company_type: "service" });
    expect(g.status).toBe(200);
    goalId = g.body.goal.id;
    expect(g.body.goal.role_label).toBe("Data Analyst");
    expect(g.body.goal.rounds).not.toContain("system_design");

    let r = await api("POST", "/sessions", { goalId, kind: "diagnostic" });
    expect(r.status).toBe(200);
    const analystTopics = new Set([...ROLES.data_analyst.topics.aptitude!, ...ROLES.data_analyst.topics.technical_mcq!, ...ROLES.data_analyst.topics.technical_interview!, ...ROLES.data_analyst.topics.hr!]);
    let turn = r.body.current;
    let n = 0;
    while (turn && n++ < 30) {
      expect(analystTopics.has(turn.topic), `unexpected topic ${turn.topic}`).toBe(true);
      const a = await answer(r.body.session.id, turn, true);
      expect(a.status).toBe(200);
      turn = a.body.next;
    }
    expect(n).toBeGreaterThanOrEqual(10);
  });

  it("lists subjects with available question counts", async () => {
    const r = await api("GET", "/subjects");
    expect(r.status).toBe(200);
    expect(r.body.subjects.length).toBe(Object.keys(SUBJECTS).length);
    for (const s of r.body.subjects) expect(s.available, s.key).toBeGreaterThanOrEqual(s.questions);
  });

  it("runs a subject test with no unlocking, scores it, and records it per subject", async () => {
    const r = await api("POST", "/sessions", { goalId, kind: "subject", subjectKey: "os" });
    expect(r.status).toBe(200);
    expect(r.body.session.subject.label).toBe("Operating Systems");
    expect(r.body.session.deadline - Date.parse(r.body.session.started_at)).toBe(SUBJECTS.os.timeLimitMin * 60_000);
    let turn = r.body.current;
    let report: any = null;
    let i = 0;
    while (turn) {
      expect(turn.topic).toBe("Operating Systems");
      const a = await answer(r.body.session.id, turn, i++ % 5 !== 0); // 80% correct
      turn = a.body.next;
      report = a.body.report;
    }
    expect(i).toBe(SUBJECTS.os.count);
    expect(report.subject.key).toBe("os");
    expect(report.score).toBeGreaterThan(60);
    const list = await api("GET", "/subjects");
    const os = list.body.subjects.find((s: any) => s.key === "os");
    expect(os.attempts).toBe(1);
    expect(os.best).toBeCloseTo(report.score, 0);
  });

  it("a second attempt reuses least-recently-seen questions once the bank runs dry, never repeating within a test", async () => {
    // OS has exactly 10 MCQs and the first attempt used all 10.
    const r = await api("POST", "/sessions", { goalId, kind: "subject", subjectKey: "os" });
    expect(r.status).toBe(200);
    const ids = new Set<string>();
    let turn = r.body.current;
    while (turn) {
      expect(ids.has(turn.question.id)).toBe(false);
      ids.add(turn.question.id);
      turn = (await answer(r.body.session.id, turn, true)).body.next;
    }
    expect(ids.size).toBe(SUBJECTS.os.count);
  });

  it("rejects unknown subjects", async () => {
    expect((await api("POST", "/sessions", { goalId, kind: "subject", subjectKey: "astrology" })).status).toBe(400);
  });

  it("records typing results with standard WPM maths and rejects implausible speeds", async () => {
    const r = await api("POST", "/typing", { passage_id: "p1", seconds: 60, typed_chars: 200, correct_chars: 190, errors: 4 });
    expect(r.status).toBe(200);
    expect(r.body.result.gross_wpm).toBe(40);
    expect(r.body.result.net_wpm).toBe(36);
    expect(r.body.result.accuracy).toBe(95);
    const bot = await api("POST", "/typing", { passage_id: "p1", seconds: 10, typed_chars: 2000, correct_chars: 2000, errors: 0 });
    expect(bot.body.saved).toBe(false);
    const subj = await api("GET", "/subjects");
    expect(subj.body.typing.best).toBe(36);
  });

  it("serves GenAI/ML scenario questions in the interview round and GenAI/ML design in system design", async () => {
    const prev = cookie;
    cookie = "";
    await api("POST", "/auth/signup", { email: `role-ai-${Date.now()}@test.local`, password: "password123", name: "AI Tester", consent: true });
    const g = await api("POST", "/goals", { role_key: "ai_engineer", experience: "3-5", daily_hours: 2, company_type: "product" });
    expect(g.status).toBe(200);
    expect(g.body.goal.rounds).toContain("system_design");
    const d = await api("POST", "/sessions", { goalId: g.body.goal.id, kind: "diagnostic" });
    expect(d.status).toBe(200);
    for (let t = d.body.current, i = 0; t && i < 40; i++) t = (await answer(d.body.session.id, t, true)).body.next;
    // Unlocking is covered elsewhere; here mark the earlier rounds of the placed level as passed.
    const goal = await one<{ placed_level: number }>(`SELECT placed_level FROM goals WHERE id=$1`, [g.body.goal.id]);
    for (const r of ["aptitude", "technical_mcq", "coding", "system_design"])
      await q(`INSERT INTO round_progress (goal_id, level, round_key, best_score, last_score, attempts, passed, updated_at) VALUES ($1,$2,$3,90,90,1,true,now())`, [g.body.goal.id, goal!.placed_level, r]);
    for (const roundKey of ["technical_interview", "system_design"] as const) {
      const r = await api("POST", "/sessions", { goalId: g.body.goal.id, kind: "practice", roundKey });
      expect(r.status, JSON.stringify(r.body)).toBe(200);
      const topics = new Set(ROLES.ai_engineer.topics[roundKey]!);
      let turn = r.body.current;
      let n = 0;
      const seen = new Set<string>();
      while (turn && n++ < 6) {
        expect(topics.has(turn.topic), `unexpected topic ${turn.topic}`).toBe(true);
        seen.add(turn.topic);
        const a = await answer(r.body.session.id, turn, false);
        expect(a.status).toBe(200);
        turn = a.body.next;
      }
      expect(n).toBeGreaterThanOrEqual(1);
    }
    cookie = prev;
  });
});
