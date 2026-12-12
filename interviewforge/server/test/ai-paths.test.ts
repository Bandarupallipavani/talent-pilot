/**
 * Exercises the AI-enabled code paths with a stubbed Claude wrapper (no network, deterministic outputs):
 * interviewer lead-ins, AI evaluation + follow-ups, resume-personalised questions, interviewer notes carried
 * into later rounds, and the generate → sandbox-verify → validate → dedupe → save pipeline.
 */
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import type { AddressInfo } from "node:net";
import type { Server } from "node:http";

process.env.RATE_LIMIT_MULTIPLIER = "1000";
const calls: { task: string; system: string; user: string }[] = [];
let generatorReply: any = { questions: [] };

vi.mock("../src/ai/client", async (orig) => {
  const real: any = await orig();
  return {
    ...real,
    aiStatus: () => ({ configured: true, model: "stub", circuitOpen: false }),
    userTokensUsedToday: async () => 0,
    aiJSON: async (o: any) => {
      calls.push({ task: o.task, system: o.system, user: o.user });
      switch (o.task) {
        case "interviewer_turn":
          return { utterance: "Good. Let's go a level deeper." };
        case "evaluate":
          return {
            verdict: "partial", accuracy: 6, depth: 5, communication: 7, confidence: 6,
            model_answer: "Stub model answer", concept: "Stub concept", why: "Stub why",
            common_mistakes: ["m1"], edge_cases: ["e1"], brute_force: "", optimal: "", complexity: "",
            phrasing_tip: "Lead with the definition.", improvement: "Mention trade-offs.",
            interviewer_reaction: "Hmm, okay.", follow_up: "Why would that approach break at 10x traffic?", weak_signal: "Shallow on trade-offs",
          };
        case "personal_q_resume":
          return { question: "In your campus events app, why did you choose PostgreSQL over MongoDB?", topic: "Projects", reference_answer: "Relational data, joins, transactions.", key_points: ["relational data", "joins", "transactions"] };
        case "round_notes":
          return { strengths: ["REST design"], weak_areas: ["Caching trade-offs"], note_for_next_interviewer: "Probe how they learn unfamiliar topics.", summary: "Decent round.", revision_focus: ["Caching"] };
        case "resume_extract":
          return { skills: ["React", "Node.js", "PostgreSQL"], projects: [{ name: "Campus events", tech: ["Express"], summary: "events app" }], experience_summary: "", education: "B.Tech" };
        case "generate":
          return generatorReply;
        case "validate":
          return { approved: true, confidence: 0.95, issues: [], corrected_answer: "", difficulty_estimate: 2 };
        default:
          throw new real.AIUnavailable("invalid", `no stub for ${o.task}`);
      }
    },
  };
});

const { createApp } = await import("../src/app");
const { migrate, one, pool, q } = await import("../src/db");
const { generateAndStore } = await import("../src/bank/generator");
const { runnerAvailable } = await import("../src/runner/sandbox");
await migrate();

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
  return { status: res.status, body: (await res.json()) as any };
}

describe("AI-enabled interview paths (stubbed model)", () => {
  let goalId = "";
  beforeAll(async () => {
    server = createApp().listen(0);
    base = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
    await api("POST", "/auth/signup", { email: `ai-${Date.now()}@test.local`, password: "password123", name: "Asha Rao", consent: true });
    const g = await api("POST", "/goals", { experience: "fresher", daily_hours: 2, company_type: "startup", resume_text: "Built a campus events app with Express, React and PostgreSQL." });
    goalId = g.body.goal.id;
    // Skip ahead: placed at level 1 with the earlier rounds passed so the technical interview is unlocked.
    await q(`UPDATE goals SET placed_level = 1 WHERE id = $1`, [goalId]);
    for (const r of ["aptitude", "technical_mcq", "coding"]) await q(`INSERT INTO round_progress (goal_id, level, round_key, best_score, last_score, attempts, passed) VALUES ($1,1,$2,90,90,1,true)`, [goalId, r]);
  });
  afterAll(async () => {
    await q(`DELETE FROM users WHERE email LIKE 'ai-%@test.local'`);
    await q(`DELETE FROM questions WHERE external_id IS NULL AND source = 'ai' AND topic = 'Hashing' AND prompt LIKE 'STUB%'`);
    server?.close();
    await pool.end();
  });

  it("runs a technical interview with persona lead-ins, follow-ups, a resume question and notes", async () => {
    let r = await api("POST", "/sessions", { goalId, kind: "round", roundKey: "technical_interview", level: 1 });
    expect(r.status).toBe(200);
    const sid = r.body.session.id;
    let turn = r.body.current;
    expect(turn.persona.name).toBe("Vikram Shah");
    expect(turn.intro).toBe("Good. Let's go a level deeper.");

    const kinds: string[] = [];
    let personalised = false;
    let last: any;
    for (let i = 0; i < 40 && turn; i++) {
      kinds.push(turn.kind);
      if (turn.personalized === "resume") personalised = true;
      last = await api("POST", `/sessions/${sid}/answer`, { turnId: turn.id, answer: "Because it scales and is simple to reason about, mostly." });
      expect(last.status).toBe(200);
      expect(last.body.evaluation.source).toBe("ai");
      turn = last.body.next;
    }
    // 6 main questions, each with up to 2 AI follow-ups
    expect(kinds.filter((k) => k === "main")).toHaveLength(6);
    expect(kinds.filter((k) => k === "follow_up").length).toBe(12);
    expect(personalised).toBe(true);
    expect(last.body.report.notes.weak_areas).toContain("Caching trade-offs");

    // Follow-up evaluations receive the original question + answer as context
    const fuEval = calls.find((c) => c.task === "evaluate" && c.user.includes("This is a follow-up question"));
    expect(fuEval?.user).toContain("Original question:");
    // Untrusted candidate text is fenced
    expect(calls.find((c) => c.task === "evaluate")!.user).toMatch(/<candidate_answer>[\s\S]*<\/candidate_answer>/);
  });

  it("carries the technical lead's notes into the managerial round", async () => {
    await q(`INSERT INTO round_progress (goal_id, level, round_key, best_score, last_score, attempts, passed) VALUES ($1,1,'technical_interview',85,85,1,true) ON CONFLICT (goal_id, level, round_key) DO UPDATE SET passed = true`, [goalId]);
    calls.length = 0;
    const r = await api("POST", "/sessions", { goalId, kind: "round", roundKey: "managerial", level: 1 });
    expect(r.status).toBe(200);
    expect(r.body.current.persona.name).toBe("Ananya Kulkarni");
    await api("POST", `/sessions/${r.body.session.id}/answer`, { turnId: r.body.current.id, answer: "In my project I took ownership of deployment and fixed our CI." });
    const ev = calls.find((c) => c.task === "evaluate");
    expect(ev?.user).toContain("Caching trade-offs");
    expect(ev?.user).toContain("Probe how they learn unfamiliar topics.");
  });

  // Validating a generated coding question runs its reference solution, which needs the Docker code runner.
  it.runIf(runnerAvailable())("generator: rejects a coding question whose reference solution fails, saves a valid one, dedupes the repeat", async () => {
    const mk = (prompt: string, ref: string) => ({
      questions: [
        {
          prompt, subtopic: "counting", options: [], correct_answer: "Use a hash map.", concept: "c", why: "w", edge_cases: [], brute_force: "", optimal: "", complexity: "O(n)",
          common_mistakes: [], follow_ups: [], phrasing_tip: "", key_points: [],
          code: { function_name: "count_unique", js_signature: "function count_unique(a){}", python_signature: "def count_unique(a):", reference_solution_python: ref,
            tests: [{ input: "[[1,2,2,3]]", expected: "3", hidden: false }, { input: "[[]]", expected: "0", hidden: true }] },
        },
      ],
    });
    generatorReply = mk("STUB: Return the number of distinct integers in the array a.", "def count_unique(a):\n    return len(a)");
    let out = await generateAndStore({ userId: null, roleKey: "fullstack", round: "coding", topic: "Hashing", difficulty: 1, qtype: "code" });
    expect(out.rejected).toBe(1);
    expect(out.approved).toHaveLength(0);

    generatorReply = mk("STUB: Return the number of distinct integers in the array a.", "def count_unique(a):\n    return len(set(a))");
    out = await generateAndStore({ userId: null, roleKey: "fullstack", round: "coding", topic: "Hashing", difficulty: 1, qtype: "code" });
    expect(out.approved).toHaveLength(1);
    const saved = await one(`SELECT source, status, validation FROM questions WHERE id = $1`, [out.approved[0]]);
    expect(saved.source).toBe("ai");
    expect(saved.status).toBe("approved");

    generatorReply = mk("STUB: Return how many distinct integers appear in the array a.", "def count_unique(a):\n    return len(set(a))");
    out = await generateAndStore({ userId: null, roleKey: "fullstack", round: "coding", topic: "Hashing", difficulty: 1, qtype: "code" });
    expect(out.duplicates).toBe(1);
  }, 60_000);
});
