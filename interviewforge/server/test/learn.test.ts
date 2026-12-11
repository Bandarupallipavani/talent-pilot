import { describe, expect, it } from "vitest";
import { MCQ_TOPICS, topicSlug, type Lesson } from "../src/content/format";
import { toQuestion } from "../src/content/load";
import { matchSection } from "../src/services/learn";
import { SUBJECTS } from "../src/domain/catalog";

const lesson = (names: string[]): Lesson => ({
  topic: "Databases & SQL",
  title: "DBMS & SQL",
  summary: "x".repeat(40),
  sections: names.map((subtopic) => ({ subtopic, summary: "summary line", body: "b".repeat(500), key_points: ["a", "b", "c"], mistakes: ["a", "b"] })),
});

describe("learn: lessons and weak-area links", () => {
  it("topic slugs are stable and unique", () => {
    expect(topicSlug("Databases & SQL")).toBe("databases-and-sql");
    expect(topicSlug("Node.js")).toBe("node-js");
    expect(topicSlug("Cloud (AWS)")).toBe("cloud-aws");
    const slugs = MCQ_TOPICS.map((t) => t.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
  });

  it("every subject topic has a content slot", () => {
    const slots = new Set(MCQ_TOPICS.map((t) => t.topic));
    for (const s of Object.values(SUBJECTS)) for (const t of s.topics) expect(slots.has(t), t).toBe(true);
  });

  it("matches a question's subtopic to a lesson section", () => {
    const L = lesson(["Joins", "Normalization", "Transactions & ACID", "Indexes"]);
    expect(matchSection(L, "Joins")).toBe("Joins");
    expect(matchSection(L, "joins")).toBe("Joins");
    expect(matchSection(L, "Transactions")).toBe("Transactions & ACID"); // legacy subtopic, longer section name
    expect(matchSection(L, "SQL basics")).toBeNull();
    expect(matchSection(L, "")).toBeNull();
    expect(matchSection(undefined, "Joins")).toBeNull();
  });

  it("content items become seedable MCQs with the first option correct and the most-asked tag", () => {
    const q = toQuestion(
      { id: "databases-and-sql-0001", subtopic: "Joins", difficulty: 2, important: true, prompt: "Which join keeps every left row?", options: ["LEFT JOIN", "INNER JOIN", "CROSS JOIN", "SEMI JOIN"], concept: "c".repeat(20), why: "w".repeat(30), companies: ["service"] },
      "Databases & SQL",
      "technical_mcq",
    );
    expect(q.correct_answer).toBe("0");
    expect(q.companies).toEqual(["most-asked", "service"]);
    expect(q.round_key).toBe("technical_mcq");
  });
});
