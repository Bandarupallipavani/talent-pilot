# Authoring curated content

Students take timed subject tests made from these MCQs. When they get a subtopic wrong, the app sends them to the
matching lesson section. Every question and lesson must therefore be correct, current and useful in a real
placement test or interview. Correctness comes before everything else.

Run `npm run content:check -- <slug>` from `server/` while you work, and `npm run content:check -- --final <slug>`
when you finish. A topic counts as done only when the `--final` check passes.

## Files for one topic

```
src/content/lessons/<slug>.json     the lesson; its sections define the topic's subtopics
src/content/bank/<slug>/01.json     MCQs, at most 60 per file (aim for 50): 01.json, 02.json, ...
```

`<slug>` is the topic name lower-cased: `&` becomes `and`, and every other run of non-letters and non-digits becomes `-`.
For example, "Databases & SQL" becomes `databases-and-sql` and "Node.js" becomes `node-js`. The validator prints every slug.

## Lesson (`lessons/<slug>.json`)

```json
{
  "topic": "Databases & SQL",
  "title": "DBMS & SQL",
  "summary": "2–4 sentences: what the topic covers and why interviewers test it.",
  "sections": [
    {
      "subtopic": "Joins",
      "summary": "One line that says what this section teaches.",
      "body": "The explanation, 150–600 words (500–5000 characters).",
      "key_points": ["3–8 short facts worth memorising"],
      "example": "Optional worked example; may contain a ```sql fenced block.",
      "mistakes": ["2–6 common mistakes students make"],
      "interview_tips": ["0–4 tips on how to answer this in an interview"]
    }
  ]
}
```

- **Sections:** 8–14, one per subtopic, covering everything that placement tests and interviews ask about the topic
  (6 is the hard minimum and 18 the maximum). Order them from fundamentals to advanced. Subtopic names are short
  (at most 40 characters) and are the exact strings the MCQs use.
- **Reader:** write for a student who just answered questions on this subtopic wrong. Explain the idea from the
  ground up, then the details that tests probe. Use concrete examples and small code or SQL snippets, not definitions alone.
- **Body markdown:** only paragraphs separated by a blank line, `- ` bullets, `1. ` numbered lists, `**bold**`,
  `` `inline code` ``, ```` ```lang ```` fenced blocks and `### ` sub-headings. No tables, HTML, links or images.
- **Wording:** your own. Never copy text from books, websites or other question banks.

## MCQs (`bank/<slug>/NN.json`, a JSON array)

```json
{
  "id": "databases-and-sql-0001",
  "subtopic": "Joins",
  "difficulty": 2,
  "important": true,
  "prompt": "Which join returns every row of the left table, with NULLs where the right table has no match?",
  "options": ["LEFT OUTER JOIN", "INNER JOIN", "CROSS JOIN", "RIGHT OUTER JOIN"],
  "concept": "One or two sentences: the concept being tested.",
  "why": "Why the correct option is right AND why each tempting wrong option is wrong.",
  "mistakes": ["optional, up to 3"],
  "tip": "optional: how to phrase this well in an interview",
  "follow": ["optional, up to 2 likely follow-up questions"],
  "companies": ["service", "product"]
}
```

- **`id`:** `<slug>-0001`, `<slug>-0002`, … numbered without gaps across all part files. Never reuse an id or renumber
  an existing one.
- **`options`:** exactly four. **The first option is the correct one.** The seed shuffles options per question, so:
  - never write "All of the above", "None of the above", "Both A and B", "Option C" or option labels like "A)";
  - make distractors plausible: real misconceptions, near-misses and commonly confused terms, never jokes;
  - keep the four options similar in length and style. Don't make the correct option the longest or the most detailed
    one; the validator rejects the topic when more than 25% of questions do this.
- **`difficulty`:** 1 = definition or recall; 2 = apply a concept or a standard snippet; 3 = trace tricky code,
  compare closely related ideas or hit an edge case; 4 = deep or multi-step reasoning, as at a product or top-tier
  company. Target mix: about 25% / 35% / 25% / 15%.
- **`important`:** true for questions that are among the most frequently asked in campus placements and interviews,
  or that test a core concept everyone must know. At least 30% (typically 40–60%).
- **`companies`:** optional style tags, only `service` (TCS, Infosys-style mass recruiters), `startup`, `product` and
  `top-tier`. Never name a real company.
- **`subtopic`:** must be exactly one of the lesson's section names. Cover every section in proportion to its weight
  in real tests; every section needs at least the minimum the validator states.
- **`prompt`:** clear and self-contained, with one unambiguous correct answer. Code goes in fenced blocks
  (```` ```js ````, ```` ```python ````, ```` ```java ````, ```` ```sql ````, ```` ```bash ````). Mix question kinds:
  concepts, "what does this print", spot the bug, pick the right command or query, and scenarios. Avoid trivia that
  depends on an exact version unless you name the version.
- **Currency:** use current versions: ES2023+, Node 20+, React 18/19, TypeScript 5, Python 3.12, Java 17/21,
  Spring Boot 3, Django 5, Kubernetes 1.30, current AWS service names.
- **Verify every code-output question by running it** before you write it down: `node -e`, `python3 -c`,
  `javac`/`java` (JDK 21), `sqlite3` (or reason carefully about Postgres/MySQL differences), and `bash`. pandas 2.2
  and NumPy 1.26 are installed. If you can't run it, be certain or leave the question out.
- **No repeats:** don't repeat a question already in the bank, even with different wording; the validator flags
  near-duplicates. The legacy questions on your topic are listed for you; don't duplicate them.

## Workflow

1. Run `npm run content:check -- --legacy <slug>` to see the questions already in the bank on your topic.
2. Write the lesson first; its section names are the subtopics.
3. Write MCQs in parts of about 50, spread across subtopics and difficulties. Run the check after each part and
   fix every error before moving on.
4. Finish with `npm run content:check -- --final <slug>`. It must print `done` for your topic.
