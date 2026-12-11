# InterviewForge

AI interview prep for students, from basics to company-ready. It runs a full multi-round interviewer, not a quiz app: onboarding (role path or a specific job description), a 15-minute adaptive diagnostic, a day-by-day plan that re-plans itself, and leveled rounds with persona interviewers. Interviewer notes carry from one round to the next. Every answer gets feedback, and the final mock ends in a hire / no-hire verdict.

```
web/     React 18 + Vite PWA (TypeScript). About 90 KB gzipped JS for students; admin and DSA code are split out.
server/  Node 24 + Express 5 (TypeScript via tsx). PostgreSQL + pgvector, Redis, Claude API, Docker code sandbox.
dsa/     DSA problem authoring, builder and validator (Python, standard library only).
```

## Quick start (local)

```bash
docker compose up -d                       # Postgres (pgvector) on :55440, Redis on :63800
cd server && cp .env.example .env          # then set JWT_SECRET and DATA_ENCRYPTION_KEY (openssl rand -hex 32)
npm install && npm run seed                # migrations + 471 curated questions + admin user (ADMIN_EMAIL / ADMIN_PASSWORD)
cd ../web && npm install && npm run build  # the API serves web/dist on the same origin
cd ../server && npm start                  # http://localhost:4600
```

After pulling changes that add migrations or questions, run `npm run seed` again (it is idempotent).

For frontend development with hot reload, run `npm run dev` in `web/` (http://localhost:5600, which proxies `/api` to :4600).

Code execution needs Docker and the `node:24-bookworm-slim` and `python:3.12-slim` images (`docker pull` them once).

**Without `ANTHROPIC_API_KEY` the app still works fully.** It serves the curated bank and grades with rules: answer keys for MCQs, test runs for code, rubric coverage for written answers. Set the key to switch on the AI interviewer, AI evaluation, question generation, JD and resume extraction, and translation.

## Roles, subject tests and typing

**Ten roles**, defined as data in `server/src/domain/catalog.ts`: Full Stack, Frontend, Backend (Node.js), Java, Python, Data Analyst, Data Scientist / ML, AI / GenAI Engineer, DevOps / Cloud, and QA / SDET. Each role lists its topics per round. System design appears only where it fits the role, and only from 3 years' experience. Questions are scoped **by topic**, not by role, so shared topics (SQL, OS, aptitude, HR) serve every role that lists them. In JD mode the role is inferred from the topics the JD stresses (`services/jd.ts → inferRole`).

**Situation-based questions** (`server/src/seed/scenarios_*.ts`): open-ended "this is happening in production, what do you do?" questions with a model answer, a key-point rubric, common mistakes and follow-ups. Technical interview topics: ML Scenarios, Deep Learning Scenarios, NLP Scenarios, GenAI Scenarios, Full Stack Scenarios (54 questions). System design topics: classic backend designs (20), ML System Design (9), GenAI System Design (10) and Full Stack Design (8). Full-stack roles get the full-stack sets, Data Scientist gets ML / DL / NLP, and AI / GenAI Engineer gets all of the AI sets.

**Subject tests** (`/subjects`): 32 stand-alone timed MCQ tests grouped as Aptitude (including Verbal Ability), Core CS, Languages, Web, Frameworks, Data, DevOps & Cloud, and Testing & Security. They need no diagnostic or unlocking, and they feed the topic heatmap. They serve unseen questions first; once a subject's bank is used up they reuse the least recently seen questions, never repeating within one test. Engine: the `subject` session kind in `services/engine.ts`; routes in `routes/subjects.ts`.

**Typing test** (`/subjects/typing`): 1–5 minutes on original passages, using standard gross/net WPM (5 characters = 1 word, uncorrected errors subtracted) and accuracy. Paste is blocked, and implausible speeds (>250 WPM) aren't recorded.

The curated bank now has **471 questions**. `npm test` checks that every role topic and every subject has enough of them.

## DSA Practice (`/dsa`)

A LeetCode-style practice area with a **live code visualizer**. Python runs **in the browser**: Pyodide (CPython compiled to WebAssembly) inside a Web Worker. Nothing is sent to the server.

```
dsa/problems/p*.py          authored problems (statement, signature, edge-case inputs, generator, reference + brute-force solution)
dsa/build.py                builds tests: expected outputs from the brute-force oracle; cross-checks solution vs oracle on 40 random inputs
dsa/validate.py             runs EVERY reference solution against ALL its tests in an isolated process (3 s/test), rejects failures,
                            duplicate titles, bad schemas and integers JavaScript can't represent; publishes web/public/dsa-data/*.json
dsa/REPORT.md               published counts per topic × difficulty, plus rejections
web/src/dsa/runner/         harness.py (runner + sys.settrace tracer), worker.ts (Pyodide), pyRunner.ts (queue, 3 s kill + restart)
web/src/dsa/viz/            model.ts (rebuilds each step: reads/writes/swaps, pointers, heap, call stack, captions), Views.tsx, Visualizer.tsx
web/src/dsa/components/     DSAPage (filters, pagination, plans, export/import), ProblemCard, Editor (CodeMirror 6)
```

```bash
python3 dsa/build.py && python3 dsa/validate.py     # regenerate + validate the bank
python3 -I -m unittest discover -s dsa/tests        # runner, tracer and validator tests (CPython)
cd web && npm test                                  # the same harness inside real Pyodide: all reference solutions + visualizer model
```

- **Runner:** auto-detects the function: the required name, its snake_case or camelCase form, a `class Solution` method, or the only `def`. It reports PASS/FAIL per test with input, output, expected value, runtime and the error line. The time limit is 3 s per test; on timeout the worker is terminated and a fresh one starts. Submit also runs the hidden tests, and marks the problem solved only if every test passes.
- **Visualizer:** re-runs your code on Test 1 600 ms after you stop typing. Steps are capped at 3,000, with a "too many steps" notice. Views: bars (reads in blue, writes and swaps in orange), pointer arrows, a sliding-window bracket, a linked list, a binary tree, a graph (visited, queue and current edge), a DP/grid table filling cell by cell, and a recursion call tree. A variables panel and call-stack breadcrumb are always shown. Controls: play/pause, step, scrubber and speed. The editor highlights the current line, and each step has a one-line caption (e.g. `wrote dp[5][2] = 2`, `node(2).next → node(1)`, `added 2 to visited`).
- **Progress** is stored in localStorage per user, in try/catch: solved problems, code, and the daily streak. Also on the page: random problem at my level, three 7-day plans (Infosys DSE, TCS NQT/Digital, product SDE-1) with day timers, and JSON export/import.
- **Bank status: 2,176 validated problems** (target 3,000), split roughly 15 / 25 / 30 / 20 / 10 % by difficulty. Every topic except Trie (47), Bit manipulation (29) and Segment tree / Fenwick (2) has 35 or more; see `dsa/REPORT.md` for the per-topic table. Families live in `dsa/problems/f*.py`; each reference solution is cross-checked against an independent brute-force oracle on random inputs and then re-run in Pyodide (`web/src/dsa/runner/pyodide.test.ts`). Company tags indicate the style of company that asks such questions; they are not verified sightings.
- **Security:** the CSP allows `'wasm-unsafe-eval'` (needed for WebAssembly) and `worker-src 'self' blob:`. Pyodide is served from this origin (`web/public/pyodide`, copied from npm by `scripts/copy-pyodide.mjs`), never a CDN. It is cached on first use, not precached.

## How the spec maps to the code

| Requirement | Where |
|---|---|
| Onboarding: role, experience, hours, company type, resume, exam date; Mode A (role) / Mode B (JD) | `web/src/pages/Onboarding.tsx`, `server/src/routes/goals.ts` |
| 15-minute adaptive diagnostic and placement | `services/engine.ts` (`DIAG_SLOTS`, placement in `finishSession`) |
| Day-by-day plan scaled to hours, daily checklist, automatic re-plan on missed days, exam-date compression | `domain/plan.ts` (pure, unit-tested), `services/plan.ts` |
| Levels Basic→Company and rounds, configurable per role and company, pass mark 80% (85% top-tier) | `domain/catalog.ts` (data only: adding a role is config) |
| Unlocking, targeted revision on failure, retake with fresh questions | `domain/progress.ts`, `engine.finishSession`, `plan.addRevisionTasks` |
| Personas per round, consistent within a round | `catalog.ROUNDS[*].persona`, `ai/tasks.ts` |
| Context across rounds (tech notes reach managerial/HR), resume- and JD-personalised questions | `round_notes` table, `goals.carriedNotes`, `tasks.personalizedQuestion` |
| One question at a time, adaptive difficulty, follow-ups and cross-questions | `engine.nextTurn` / `answerTurn` |
| Formats: MCQ (with confidence), short answer, code editor with test execution, voice, whiteboard-style design | `pages/Interview.tsx`, `components/CodeEditor.tsx`, `components/Voice.tsx`, `runner/sandbox.ts` |
| Final mock: full loop with every persona and a hire / no-hire verdict | `engine` (`final_mock`, `hiringDecision`) |
| After every answer: verdict, model answer, concept / why / mistakes / edge cases, brute force vs optimal, phrasing tip, 4 scores, one improvement | `domain/grading.ts`, `ai/tasks.evaluateAnswer`, `components/Feedback.tsx` |
| Curated bank tagged by role/topic/subtopic/difficulty/round/company/type/year; never repeat per user | `questions` + `user_question_history`; `bank/questions.pickUnseen` also skips re-worded twins by embedding |
| AI generation when the bank runs dry, second-pass validation, saved for everyone | `bank/generator.ts`. Coding questions must also pass their own tests in the sandbox. Low-confidence items go to the admin review queue. |
| Embedding duplicate checks | `bank/embeddings.ts`: local MiniLM (free, no API) with a hashing fallback, stored in pgvector |
| Spaced repetition | `domain/srs.ts` (per-topic SM-2 variant drives topic choice) |
| Dashboard: round scores, topic heatmap, streaks, study time vs goal, readiness per company type and per JD; PDF report | `services/dashboard.ts`, `services/pdf.ts`, `pages/Dashboard.tsx` |
| JD mode: PDF/DOCX/text, extraction, topics ranked by importance, gap analysis against resume, JD-tied questions, readiness, likely questions, multiple JDs, delete | `routes/goals.ts` (`/jd`), `services/jd.ts`, `services/skills.ts`, `pages/JD.tsx` |
| Free tier: per-user rate limits, daily question cap, daily AI token budget, global cost ceiling | `lib/ratelimit.ts`, `ai/client.ts` |
| PWA, low bandwidth, resume where you left off, autosave | `vite.config.ts` (Workbox), drafts saved to localStorage and the server every ~2.5 s, active sessions resume |
| Multilingual: UI in English / Hindi / Telugu; explanations translated on demand into 7 languages | `lib/i18n.ts`, `POST /turns/:id/translate` (cached) |
| Anti-cheating: timers (enforced server-side), copy/paste blocked, tab switches recorded | `Interview.tsx`, `engine.deadline`, `sessions.integrity` |
| Privacy: AES-256-GCM for resumes and JDs, contact details redacted before AI, export, delete-my-data, AI disclosure | `lib/crypto.ts`, `services/documents.ts`, `routes/me.ts`, `pages/Privacy.tsx` |
| Graceful AI failure: SDK retries, then circuit breaker, then bank and rule-based grading | `ai/client.ts` (`tryAI`) plus a fallback at every call site |
| Admin: bulk CSV/XLSX/JSON upload with dry run, edit, AI review queue, "report wrong answer" flags (auto-quarantine after 3), feedback, colleges, generation | `routes/admin.ts`, `pages/admin/Admin.tsx` |
| Auth: email/password, Google, password reset; college-admin batch view with CSV export | `routes/auth.ts`, `pages/College.tsx` |

## Claude API usage

- Model `claude-opus-5-5` (`AI_MODEL`). All calls go through `ai/client.ts` with structured outputs (zod schemas), so responses are always valid JSON of the expected shape.
- Server-side refusal fallback is on (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`). Set `AI_REFUSAL_FALLBACK=false` to turn it off.
- Effort is set per task: `low` for interviewer lead-ins, notes, translation and resume extraction; `medium` for evaluation, generation and JD extraction; `high` for the validator pass.
- Prompt-injection hygiene: everything a user or a JD supplies is fenced in tags and declared untrusted. Instruction-like lines in uploads are stripped. Outputs are schema-constrained, and no tools are exposed to the model.
- Cost controls: per-user daily token budget (`FREE_DAILY_AI_TOKENS`), a global ceiling (`GLOBAL_DAILY_AI_TOKENS`), a question cap, MCQ and code graded without AI, and generated questions cached in the shared bank. Usage is logged to `ai_usage` and shown in the admin overview.

## Tests

```bash
cd server && npm test                              # 69 tests
cd web && npm test                                 # 10 tests (Pyodide runtime + visualizer model)
python3 -I -m unittest discover -s dsa/tests       # 21 tests (runner, tracer, validator)
```

- **Domain:** plan building and re-planning, SRS, unlocking, readiness, grading, importer, document sanitising, embeddings.
- **Seed bank:** schema, topic catalog, answer-position spread. Every coding question's reference solution is run through the real sandbox against its own tests.
- **End-to-end API journey with AI off:** signup → onboarding → diagnostic → plan → pass/fail rounds → revision → JD mode → PDF → export → delete.
- **Roles and subjects:** a Data Analyst diagnostic serves only analyst topics; subject tests score, record, and reuse questions without repeats; typing WPM maths; role inference from JDs.
- **AI paths with a stubbed model:** persona lead-ins, AI follow-ups, the resume question, notes carried into the managerial round, and generator reject / accept / dedupe.

## Production notes

- **Secrets:** `JWT_SECRET` and `DATA_ENCRYPTION_KEY` are required (the server refuses to start in production without them). Keep `DATA_ENCRYPTION_KEY` backed up: losing it makes stored resumes and JDs unreadable.
- **Code runner:** each submission runs in a throwaway container with no network, a read-only filesystem, dropped capabilities, a nobody user, memory/CPU/PID limits and a hard kill on timeout. In production, run the API on a dedicated runner host (the `Dockerfile` needs the Docker socket), and set `RUNNER_DOCKER_RUNTIME=runsc` (gVisor) for kernel-level isolation.
- **Answers and scores** are not encrypted at the application level (only resumes and JDs are). Use encrypted disks and TLS.
- **Google sign-in:** set `GOOGLE_CLIENT_ID`. **Password-reset email:** set `SMTP_URL`; without it, reset links are logged to the console.

## Status and known gaps

Built: Phase 1 in full, plus the revised question bank (section 5), JD / company mode (section 9), voice answers, resume-personalised questions, and the college-admin view.

Still to do:
- **No live Claude testing.** There was no API key in the build environment, so the AI paths are only covered by stubbed-model tests. Before launch, run real sessions to tune prompts and calibrate scores.
- **Bank size.** There are 471 curated questions. With AI off, a student uses up a round's bank after roughly 2–3 attempts. With AI on, the bank tops itself up; admins can also bulk-upload.
- **Rule-based grading is coarse.** Without AI, open answers are scored by rubric keyword coverage. It's labelled as such in the UI, and follow-ups with no rubric show as "not scored".
- **DSA bank is at 2,176 of 3,000 problems.** Still thin: Trie hard/advanced, Bit manipulation medium and above, Segment tree / Fenwick. `Binary Tree Cameras` (trees family) currently fails its oracle and is left out by the builder. The phone-width layout of `/dsa` is written in CSS (the two columns stack under 700 px) but wasn't visually checked, because the test browser couldn't be resized.
- **Phase 2/3 not built:** richer company-style packs, leaderboards, a native app. Voice uses the browser Speech API (Chrome, Edge, Android), so it doesn't work in every browser. The design round is a structured text "whiteboard", not a drawing canvas.
- **Not supported yet:** email verification at signup, and scanned (image-only) PDFs (no OCR).
