# TalentPilot AI: Architecture

## 1. System overview

```
 Browser ──► Next.js web (:3000 in container, :3491 published)
               │  /api/*  rewrite (same origin: httpOnly refresh cookie stays first-party)
               ▼
            FastAPI API (:8000) ──► Postgres 16 + pgvector     (all state, vectors, workflow queue)
               │   ▲                    ▲
               │   │ WebSocket          │ SELECT … FOR UPDATE SKIP LOCKED
               │   │ (notifications)    │
               ▼   │                 Worker (N replicas): workflow executor + scheduler + reminders
             Redis ─┘ rate limits, pub/sub for realtime, worker heartbeat, idempotency keys
               │
   Optional external integrations (each behind an interface; "not configured" when keys are absent):
   Anthropic Claude · SMTP · Gmail API (OAuth) · Razorpay · ClamAV · Web Push (VAPID)
   Job sources: Greenhouse / Lever public board APIs (on) · Remotive / Arbeitnow (off: licensing) · LinkedIn (partner-only)
```

| Layer | Technology |
|---|---|
| Web | Next.js 16 (App Router), React 19, TypeScript, Tailwind 4, TanStack Query, Recharts, next-themes (light/dark) |
| API | FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg), Alembic |
| Data | PostgreSQL 16 + pgvector (384-dimension embeddings), Redis |
| AI | Deterministic engines (skills taxonomy, JD analyzer, matcher, ATS checker); optional Claude layer (`claude-opus-5-5`); local CPU embeddings (fastembed `BAAI/bge-small-en-v1.5`) |
| Delivery | Docker images for the API/worker and the web app, docker compose, GitHub Actions CI |

## 2. Agents

Each agent is registered as an `AgentSpec`, which records its key, name, description, tools and approval gates. Every run is recorded in `agent_executions`, together with the method used (`rules`, `llm` or `hybrid`), the token counts and the duration. Admins can enable or disable each agent, and its AI layer, at **Admin → AI agents**.

| # | Agent (key) | Module | Responsibility |
|---|---|---|---|
| 1 | Resume Intelligence (`resume_intelligence`) | `agents/resume_intel.py` | Parses PDF/DOCX resumes into a structured profile (skills with evidence, education, experience, projects, certifications) and embeds the profile |
| 2 | Job Discovery (`job_discovery`) | `agents/jobs.py` | Syncs authorised sources, deduplicates by content hash, and expires closed postings |
| 3 | JD Intelligence (`jd_intelligence`) | `agents/jobs.py` | Extracts required and preferred skills, degree, experience, seniority and work mode, then scores jobs against students |
| 4 | ATS Optimization (`ats_optimizer`) | `agents/ats_apply.py` | Keyword, section and format checks; builds tailored PDF/DOCX versions using only substantiated content; scores always carry a disclaimer |
| 5 | Application (`application`) | `agents/ats_apply.py`, `services/apply_forms.py` | Reads the employer's real form (Greenhouse API / Lever page) and plans truthful answers, prepares the cover letter, checks eligibility, then **waits for student approval**. Afterwards the Chrome extension fills the form in the student's browser; the student submits |
| 6 | Continuous Monitoring (`job_monitoring`) | `agents/monitoring.py` | Per-student monitors with an interval; alerts on new matches above the student's threshold |
| 7 | Candidate Matching (`candidate_matching`) | `agents/recruiting.py` | Ranks an agency's students against a hiring requirement, with explanations; anyone missing a mandatory requirement is marked ineligible |
| 8 | HR Communication (`hr_communication`) | `agents/recruiting.py` | Drafts outreach and follow-ups to HR contacts, which a human approves before sending; respects do-not-contact |
| 9 | Student Communication (`student_communication`) | `agents/monitoring.py` | In-app, realtime and email notifications, a daily digest and interview reminders |
| 10 | Email Intelligence (`email_intelligence`) | `agents/email_intel.py` | Classifies, extracts from and summarises recruitment email; flags prompt injection; drafts replies but never sends them on its own |
| 11 | Career Intelligence (`career_intelligence`) | `agents/career.py` | Role fit, skill demand from live postings, missing skills with learning resources, a 90-day roadmap |
| 12 | Interview Prep (`interview_prep`) | `agents/career.py` | Question sets from a curated bank, mock answers with rubric feedback, readiness score |
| 13 | Referral (`referral`) | `agents/referral.py` | Finds people the student knows (imported LinkedIn connections) at companies they match with, ranks them by how close their role is to the job, and drafts a short message using only profile facts. **Every message waits for the student's approval**; LinkedIn messages are then sent by the student, email ones go through the approved-email outbox. One follow-up suggestion after 7 days |
| 14 | Learning (`learning`) | `agents/learning.py` | With the student's permission, reads their public GitHub repositories and records which architectures and practices the code shows, with file-level evidence. Orders 14 learning tracks by how many of the student's matched jobs ask for them. Never edits the resume |

**The LLM layer.** `services/llm.py` wraps third-party text in `<untrusted_document>` tags and tells the model to treat it as data. The model's output is validated against the source. For example, a skill the model adds is kept only if it comes with a quote that actually occurs in the resume. So the LLM can refine results but cannot invent facts. Without `ANTHROPIC_API_KEY`, every agent returns its deterministic result.

## 3. Workflows (durable orchestration)

`agents/orchestrator.py` defines the workflows as ordered steps, each owned by an agent:

| Workflow | Steps |
|---|---|
| `student_onboarding` | process_resume → match jobs |
| `student_application` | prepare_application → **approval gate** → handoff |
| `job_sync` / `job_reanalyze` / `job_rematch` | sync_source → analyse → rematch |
| `job_monitor`, `career_report`, `agency_requirement`, `email_sync`, `student_email`, `send_email` | single step each |

- **Storage:** runs live in `workflow_runs`, with the status, current step, per-step state, attempts and `next_attempt_at`.
- **Claiming:** the worker claims runs with `FOR UPDATE SKIP LOCKED`, so any number of worker replicas is safe.
- **Retries:** a failed step retries with exponential backoff up to `max_attempts`.
- **Stale runs:** a run whose lock is older than 15 minutes is reclaimed.
- **Priority:** user-triggered workflows get priority 0. Lane 0 of every worker only takes interactive work, so a student never waits behind a batch job sync.
- **Approval gates:** these put the run into `waiting_approval`. Only an explicit action by the user resumes it (`resume_after_approval`).
- **Idempotency:** idempotency keys (a unique index) prevent duplicate runs, for example on double clicks or repeated syncs.

## 4. Data model (main tables)

| Area | Tables |
|---|---|
| Identity and tenancy | `organizations` (kind: platform/agency/employer/personal), `users`, `roles`, `agency_members`, `employers`, `companies`, `hr_contacts`, `refresh_sessions` |
| Candidate | `students`, `candidate_profiles` (with `embedding vector(384)`), `education`, `student_skills` (with evidence), `experiences`, `projects`, `certifications`, `resumes`, `resume_versions`, `student_consents`, `job_monitors` |
| Jobs | `job_sources`, `jobs` (with embedding), `job_requirements`, `job_skills`, `job_matches`, `ats_analyses`, `applications`, `application_history`, `interviews` |
| Recruiting | `hiring_requirements`, `candidate_shortlists`, `email_accounts`, `email_messages`, `email_drafts`, `email_templates`, `notifications` |
| Network and learning | `connected_accounts` (LinkedIn/GitHub link per user, token encrypted, GitHub analysis in `data`), `network_contacts` (imported connections, email encrypted, do-not-contact flag), `referral_requests` (draft → approved → sent → replied/referred/declined, with history) |
| Platform | `extension_tokens`, `workflow_runs`, `agent_executions`, `agent_configs`, `audit_logs`, `subscription_plans`, `subscriptions`, `payments`, `api_usage`, `career_reports`, `interview_prep_sessions` |

Every tenant-owned row carries an `org_id`. Route handlers load tenant data with `get_or_404(..., org_id=principal.org_id)`, so a cross-tenant ID returns 404 and doesn't reveal that the row exists.

**Matching score.** The score is a weighted sum. When a requirement lists no skills, the semantic weight absorbs the skills weight.

| Component | Weight |
|---|---|
| Skills | 0.45 |
| Experience | 0.20 |
| Education | 0.15 |
| Semantic similarity | 0.10 |
| Preferences | 0.10 |

Eligibility is computed separately from the score. A candidate missing a mandatory skill, the minimum degree or the minimum experience is ineligible, however high their score. Ineligible candidates cannot be advanced, shared or scheduled.

## 5. Security model

**Authentication**
- Passwords are hashed with Argon2id.
- Access tokens are JWTs that expire after 30 minutes.
- Refresh tokens:
  - are rotated on every use;
  - travel in an httpOnly, SameSite=Strict, `Path=/api/auth` cookie, which is Secure in production;
  - are grouped into session families, and reusing a rotated token revokes the whole family.
- A login is locked after repeated failures.

**Authorisation**
- Each route requires a role: student, agency_admin/recruiter, employer or super_admin.
- Tenant scoping is applied on every query.

**Consent**
- `student_consents` has two scopes, `agency_management` and `share_with_employer`; the second can be per requirement or per company.
- `consent_granted()` is checked at every point where data crosses a boundary:
  - sharing a candidate with an employer;
  - moving a candidate to an employer-facing stage;
  - scheduling an interview;
  - the employer's candidate list and its decision and interview endpoints;
  - send time for emails that contain candidate data.
- When consent is revoked, the candidate disappears from the employer's view. The employer keeps its own interview records, but the candidate's name is redacted.

**Approvals**
- Application submission, outbound email, and sharing all need an explicit human action.
- Drafts addressed to a do-not-contact HR contact are cancelled at send time and audited.

**Untrusted input**
- Uploads are checked by type and magic bytes, size-limited, and deduplicated by hash. When ClamAV is configured, they are also scanned.
- Stored files are encrypted at rest with Fernet (`ENCRYPTION_KEY`).
- Email bodies are scanned for prompt-injection patterns. Flagged sentences are left out of summaries, and the user sees a warning.
- CSV exports neutralise formula injection.

**Secrets**
- In production, the app refuses to start without a strong `JWT_SECRET` and a valid `ENCRYPTION_KEY`.
- OAuth tokens are stored encrypted.

**Transport and headers**
- The API sends HSTS (in production), `X-Content-Type-Options` and `X-Frame-Options: DENY`; the web app sends a referrer policy and a permissions policy.
- CORS is restricted to `CORS_ORIGINS`.

**Rate limits**
- Authenticated users each get their own budget.
- Each IP also has an overall ceiling.
- Auth endpoints have their own, stricter limit.

**Audit**
- The `audit_logs` table records sign-ins, consent decisions, approvals, sharing, exports, deletions and admin changes.
- Super admins can read the log at **Admin → Audit log**.

**Privacy**
- Self-service data export (JSON) and account deletion are in **Settings → Privacy**.
- Employers never receive candidate contact details through TalentPilot.

## 6. Browser extension (assisted applying)

`extension/` is a Manifest V3 Chrome extension.

- **Pairing:** it pairs with a single-use code from **Settings → Browser extension**. The code exchange happens at `POST /api/extension/pair`.
- **Token:** the extension then holds a 90-day token. Only the token's SHA-256 is stored, in `extension_tokens`. The token is accepted only by `/api/extension/*` and can be revoked by the student.
- **Fetching:** for an approved, unsubmitted application, it fetches the package (field keys, approved answers, profile basics) and the files (tailored resume PDF, cover-letter PDF).
- **Filling:** it fills the employer's form in the student's tab and reports `filled`.
- **Submitting:** the student submits. The extension then reports `submitted` when the employer's confirmation page loads, and the API only accepts that if the page is on the same site as the job's application URL. The application becomes `applied`, with `submission_method = extension_assisted`.

The extension never clicks Submit or interacts with CAPTCHAs. Both forms observed in production (Greenhouse and Lever) use reCAPTCHA or hCaptcha, which is why submission stays with the student.

## 7. Realtime and notifications

- **Storage:** notifications are written to `notifications` and published on Redis.
- **Delivery:** the API's WebSocket endpoint pushes them to the user's open tabs. On receipt, the web client shows a toast and refetches its active queries, so open pages update without a reload.
- **Email copies:** for high-priority notifications, these go out over SMTP when it is configured and the user's preferences allow it.

## 8. Billing

- **Plans** live in `subscription_plans` (seeded, and editable at **Admin → Plans & revenue**). Each plan sets AI credits and limits.
- **Metering:** usage is recorded in `api_usage`. When credits run out, the API returns HTTP 402.
- **Paid checkout** uses a Razorpay order, then server-side signature verification (`/billing/verify`), with a webhook as backup.
- **Without Razorpay keys:** paid plans say that payments aren't configured, and free plans still work.

## 9. Deployment

[DEPLOYMENT.md](DEPLOYMENT.md) has the full runbook. In short:

- **Images:**
  - `backend/Dockerfile` builds one image for the API, the worker and the migration job. It runs as a non-root user and includes the embedding model.
  - `frontend/Dockerfile` builds the Next.js standalone server, also non-root, with Alpine updates applied and no package managers. `BACKEND_URL` is a build argument, because Next.js fixes rewrites at build time. The browser opens the realtime websocket on its own origin (`/api/ws`).
- **Servers (`deploy/compose.yml`):**
  - Caddy terminates TLS (automatic certificates) and is the only published service. It sends `/api/*` and the websocket to the API, and everything else to the web app.
  - A one-shot `migrate` service (`python -m app.migrate`) runs before the API starts. After a rollback to an older image it skips migrations instead of failing.
  - Postgres and Redis sit on an internal network with no internet access. Redis requires a password.
  - `deploy.sh` pulls a tag, backs up, starts with `--wait`, smoke-tests, and rolls back to the previous tag if anything fails. `backup.sh` and `restore.sh` handle the database dump and the storage volume.
- **Local (`docker-compose.yml`):** the same Caddy configuration in front of images built from source, on `localhost:3491`.
- **InterviewForge (`forge`, `forge-db`):** the interview practice area, served by Caddy at `/forge` on the same origin. Its own Postgres; Redis is shared through logical DB 1. The image is built with `VITE_BASE=/forge/` and without the Docker engine packages, and runs as an unprivileged user with the server-side code runner off. `backup.sh` dumps its database too.
- **Scaling:** the API is stateless; run several replicas behind the proxy. Worker replicas scale horizontally (claiming is lock-safe). Postgres is the system of record.
- **CI/CD (GitHub Actions):**
  - **CI**, on every PR and before every release: lint, migrations and drift check, pytest, the frontend checks, the browser-extension end-to-end test in Chromium, and a smoke test of the production compose stack built from the PR's images.
  - **Release:** publishes SHA-pinned images with provenance and SBOMs to GHCR, scans them (fixable High or Critical findings block the release), deploys `main` to staging and version tags to production after approval.
  - **Security:** `pip-audit`, `npm audit` and CodeQL weekly and on PRs; Dependabot for dependencies, base images and actions.

## 10. Referrals, learning and the practice area

**LinkedIn.** LinkedIn's public APIs don't let an app read a member's connections or send messages, and scraping or automating linkedin.com breaks its terms. So the platform doesn't try:
- "Sign In with LinkedIn using OpenID Connect" (`openid profile email`) only confirms the student's LinkedIn identity (`services/linkedin.py`, `api/routes/connections.py`).
- Connections come from the student's own data export (`Connections.csv`). It is parsed defensively (untrusted input, 5 MB cap, only `linkedin.com` profile links kept) and stored for that student only, with emails encrypted. Re-importing updates people who changed jobs and keeps the student's notes and do-not-contact flags. Delete-all removes every contact and the requests to them.
- Company matching normalises legal suffixes and matches whole words, so "Stripe, Inc." matches "Stripe" but "Metaverse Labs" doesn't match "Meta".
- The referral agent drafts and the student approves. For LinkedIn the student copies the approved message and sends it themselves, then marks it sent. For email, an approved `EmailDraft` (kind `referral_request`) is queued in the existing outbox, with the student's address as Reply-To. Sending it marks the request sent.

**GitHub.** OAuth (`read:user`) or, when OAuth isn't configured, a username link that is labelled unverified. The analysis (`services/github.py`) is bounded: up to 30 public, non-fork, non-archived repositories listed and 8 scanned in depth, with at most 4 manifests each. It detects frameworks from dependency manifests and architecture signals from the file tree, such as layered, hexagonal, CQRS, microservices, event-driven, IaC and CI. Every signal keeps the repository and file that showed it. Findings shape the learning page only. They are never added to the resume or shown to employers. Example repositories come from GitHub's search API, live and cached for a day, and are never generated.

**InterviewForge, at `/forge`.** InterviewForge is a separate service, so its code and data stay its own. It is served on TalentPilot's origin and embedded in the interview-prep page in a same-origin frame.
- **Single sign-on:** `POST /api/forge/sso` returns a 60-second HS256 token (`iss talentpilot`, `aud interviewforge`, unique `jti`). The browser sends it in a request body to `/forge/api/auth/talentpilot`. InterviewForge verifies it, rejects a replayed `jti`, and signs in the account linked to that TalentPilot user.
- **Consent:** InterviewForge creates an account only with the student's explicit consent. It links an existing InterviewForge account (same email) only while the student is signed in to that account, and also with consent. Otherwise it answers `link_required`.
- **No stale sessions:** the page re-runs sign-on on every visit, so the frame never shows a previous user's session. TalentPilot sign-out also ends the `/forge` session. The InterviewForge cookie is scoped to `/forge`.
- **What is shared:** only the name and email, plus a job's title, company and description when the student chooses "Practise for one of my jobs".
- **Security consequence:** InterviewForge shares an origin with TalentPilot, so a script-injection bug in it would reach TalentPilot's API as the signed-in user. Its dependencies are therefore audited in CI with TalentPilot's (`security.yml`), and its image goes through the same scan gate.
- **Headers:** `/forge` responses carry InterviewForge's own CSP and `X-Frame-Options: SAMEORIGIN`; everything else keeps `DENY`. Only the interview-prep page delegates the microphone to the frame, for spoken answers.

