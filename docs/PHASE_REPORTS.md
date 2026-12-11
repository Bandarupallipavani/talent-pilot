# Development reports, by phase

This file brings the development reports for all 13 phases into one place. Each phase lists the completed modules, the main files, database changes, integration status, test results and remaining tasks. Paths are relative to `backend/app/` and `frontend/src/app/(portal)/` unless they start with a top-level folder.

**Database migrations** (`backend/alembic/versions/`):

| Migration | What it adds |
|---|---|
| `d3dca374a446_initial_schema` | The full schema (all tables listed in ARCHITECTURE §4), the pgvector extension and the vector columns |
| `609fa219e0ef_job_analyzer_version` | `jobs.analyzer_version`, so postings can be re-analysed when the JD engine improves |
| `38c2fce35d0c_workflow_priority_and_search_indexes` | Workflow priority lanes, the search and claim indexes, and HNSW vector indexes |
| `d1537c6a280b_extension_tokens_and_application_form_schema` | `extension_tokens`, and `applications.form_schema` |

`alembic check` reports no drift between the models and the migrations.

**Test suite at the time of writing:** 66 tests pass: 45 engine tests and 21 API integration tests. `ruff` is clean. The frontend passes `tsc --noEmit`, `eslint --max-warnings=0` and `next build`. The browser-extension end-to-end test passes 28 of 28 checks.

---

## Phase 1: Architecture, authentication, database and user roles

- **Completed:**
  - FastAPI app with security headers, CORS, request IDs and structured error logging.
  - Async SQLAlchemy, Alembic, and the Redis client.
  - Sign-up for students, agencies and employers.
  - Argon2id passwords, account lockout after failed logins, and JWT access tokens.
  - Refresh-token rotation with reuse detection, carried in an httpOnly cookie for the web app.
  - Roles: student, agency_admin, recruiter, employer and super_admin.
  - Tenant scoping and per-user/per-IP rate limits.
  - Audit log, and the idempotent seed.
- **Files:** `core/{config,db,deps,security,permissions,redis}.py`, `api/routes/auth.py`, `models/{base,identity}.py`, `seed.py`, `main.py`; frontend `lib/api.ts`, `lib/auth.tsx`, `(public)/login`, `(public)/register`.
- **Database changes:** `organizations`, `users`, `roles`, `agency_members`, `employers`, `companies`, `refresh_sessions`, `audit_logs`.
- **Integrations:** none needed.
- **Tests:**
  - `test_register_validation`
  - `test_login_lockout_after_repeated_failures`
  - `test_refresh_rotation_and_reuse_detection`
  - `test_web_session_uses_httponly_refresh_cookie`
  - `test_unauthenticated_and_wrong_role`
  - `test_security_headers_present`
- **Remaining:** SSO/SAML for enterprise tenants, and multi-factor authentication.

## Phase 2: Student portal and resume intelligence

- **Completed:**
  - PDF/DOCX upload with magic-byte type detection, macro, JavaScript and encrypted-file rejection, optional ClamAV, and hash deduplication.
  - Encrypted storage.
  - Section parser with evidence-backed skills, education, experience/internships, projects and certifications.
  - Missing-information detection, multiple resume versions, primary-resume selection and reprocessing.
  - Profile editing, data export and account deletion.
- **Files:** `agents/resume_intel.py`, `services/{resume_parser,documents,storage,skills_taxonomy,embeddings}.py`, `api/routes/student.py`; frontend `student/{page,resumes,profile}`, `settings`.
- **Database changes:** `students`, `candidate_profiles` (embedding), `education`, `student_skills`, `experiences`, `projects`, `certifications`, `resumes`, `resume_versions`.
- **Integrations:** local embeddings are operational. The LLM enrichment step is implemented, and runs once `ANTHROPIC_API_KEY` is set.
- **Tests:**
  - `test_contact_extracted`, `test_education_and_degree`, `test_skills_are_evidenced`, `test_internship_experience`
  - `test_pdf_and_docx_parse_identically`
  - The four scan tests
  - `test_upload_rejects_disguised_and_duplicate_files`
  - `test_resume_onboarding_builds_profile`
  - `test_data_export_and_account_deletion`
- **Remaining:** OCR for scanned (image-only) PDFs. Today those are rejected with a clear message.

## Phase 3: Job discovery and job-description analysis

- **Completed:**
  - Greenhouse and Lever board connectors, plus Remotive, Arbeitnow and LinkedIn connectors (see Integrations).
  - Content-hash deduplication, expiry detection and per-source sync intervals.
  - JD analyser: required and preferred skills, degree, experience range, seniority, job function, work mode and employment type.
  - Student–job matching with explanations.
- **Files:** `agents/jobs.py`, `services/sources/{base,connectors}.py`, `services/{jd_analyzer,matching,text}.py`, `api/routes/jobs.py`; frontend `student/{matches,search,jobs/[id]}`, `admin/sources`.
- **Database changes:** `job_sources`, `jobs` (embedding, analyzer_version), `job_requirements`, `job_skills`, `job_matches`.
- **Integrations:** Greenhouse and Lever are **operational**: 17 enabled sources and about 4,600 active real postings in the dev database. Remotive and Arbeitnow are disabled pending licensing. LinkedIn is interface-only (partner program).
- **Tests:**
  - `test_jd_requirements`, `test_experience_range[*]`, `test_job_function[*]`, `test_seniority[*]`
  - The five matching-suitability tests
- **Remaining:** add more employer boards (an admin task), and Ashby/Workable connectors.

## Phase 4: ATS optimisation and resume generation

- **Completed:**
  - Original and final ATS estimates, broken down into keywords, skills, education, experience and formatting.
  - Keyword-gap report and before/after comparison.
  - Job-specific PDF and DOCX resumes, built only from substantiated profile content. The rewrite validator rejects invented skills and numbers.
  - Every score response carries the disclaimer.
- **Files:** `agents/ats_apply.py`, `services/{ats,resume_render}.py`; frontend `student/jobs/[id]`, `components/ats.tsx`.
- **Database changes:** `ats_analyses`, `resume_versions`.
- **Integrations:** the LLM rewrite is optional. Its output is validated, or dropped.
- **Tests:**
  - `test_ats_score_has_components`
  - `test_optimize_never_adds_unsupported_skills`
  - `test_validate_rewrite_rejects_invented_skills_and_numbers`
  - `test_ats_keywords_never_span_punctuation`
  - `test_ats_endpoints_carry_disclaimer_and_stay_truthful`
- **Remaining:** more resume templates.

## Phase 5: Application preparation and submission

- **Completed:**
  - The Application agent selects a resume, writes the cover letter and answers, and checks eligibility. It then stops at the `waiting_approval` gate.
  - The student reviews, edits, and approves or declines.
  - Guided manual submission: the student opens the employer's page, applies there, and records the confirmation reference.
  - Application stages from *Discovered* to *Joined*, with a timeline.
- **Files:** `agents/{ats_apply,orchestrator}.py`, `api/routes/student.py`; frontend `student/applications/{page,[id]}`.
- **Database changes:** `applications`, `application_history`, `workflow_runs`, `agent_executions`.
- **Integrations:** there is no automated submission to third-party sites, by design (no CAPTCHA bypass, no submitting on the student's behalf). No fake confirmations are generated; the reference is whatever the student enters.
- **Tests:**
  - `test_application_requires_explicit_student_approval`
  - The workflow tests: idempotency and priority, retry and backoff, stale-lock recovery
- **Assisted applying (added after the first delivery):**
  - The agent reads the real Greenhouse or Lever form and plans each answer. It fills from the profile or drafts the answer, and marks a question as needing the student when only they can answer it.
  - Approval is blocked while required questions are unanswered.
  - The Chrome extension (`extension/`) fills the form in the student's browser, attaches the tailored resume, and highlights anything left.
  - The student submits, and the employer's confirmation page marks the application as applied.
  - Tests:
    - 6 new backend tests (`tests/test_extension.py`).
    - A 28-check Chromium end-to-end run (`extension/tests/e2e.js`) against local replicas of the live Greenhouse and Lever forms. All checks pass.
- **Remaining:**
  - Run the extension once on a real live posting (fill only, no submit), to confirm the real react-select and file widgets behave like the replicas.
  - Publishing to the Chrome Web Store.

## Phase 6: Continuous monitoring and real-time notifications

- **Completed:**
  - Per-student job monitors with an interval and score threshold.
  - Scheduler in the worker.
  - Notifications over Redis pub/sub and WebSocket, with toasts, and active queries refetch so pages update live.
  - Optional browser notifications while the app is open.
  - Daily digest and interview reminders.
  - Email copies of high-priority items, sent over SMTP when it is configured.
- **Files:** `agents/monitoring.py`, `worker.py`, `services/events.py`, `api/routes/notifications.py`; frontend `lib/realtime.tsx`, `notifications`, `settings`.
- **Database changes:** `job_monitors`, `notifications`.
- **Integrations:** SMTP is implemented, and off until configured. Background web push is **not implemented** (see INTEGRATIONS.md).
- **Tests:** covered by the API flows. The realtime path was verified in the browser (a toast arrived when an application was approved).
- **Remaining:** background web push (service worker plus sender).

## Phase 7: Agency portal and candidate database

- **Completed:**
  - Student invites; when email isn't sent, the invite link is shown instead.
  - Filters, semantic search and CSV export (formula-safe).
  - Student detail with resume upload and workflow progress.
  - Consent requests and status.
  - Team management.
- **Files:** `api/routes/agency.py`, `agents/recruiting.py`; frontend `agency/{page,students,students/[id],team}`.
- **Database changes:** `student_consents`, `agency_members`.
- **Integrations:** none needed.
- **Tests:** `test_agency_consent_and_tenant_isolation`, `test_csv_export_neutralizes_formulas`.
- **Remaining:** bulk resume import.

## Phase 8: HR portal and AI candidate matching

- **Completed:**
  - Hiring requirements, created manually or extracted from a pasted JD or email.
  - Employer job posts.
  - Sharing a requirement with an agency.
  - Ranked matching with per-component explanations; candidates missing a mandatory requirement are ineligible.
  - Consent-gated sharing.
  - Employer decisions, feedback and interview scheduling, only while consent is live.
  - Redaction after consent is revoked.
- **Files:** `api/routes/{employer,agency}.py`, `agents/recruiting.py`, `services/matching.py`; frontend `employer/*`, `agency/requirements/*`, `components/agency.tsx`.
- **Database changes:** `hiring_requirements`, `candidate_shortlists`, `interviews`.
- **Integrations:** none needed.
- **Tests:** `test_ineligible_candidates_are_never_advanced`, and `test_employer_sees_only_consented_shared_candidates`. The latter covers decisions, interviews, revocation, redacted interview records and consent-aware counts.
- **Remaining:** none blocking.

## Phase 9: Gmail integration and email intelligence

- **Completed:**
  - Gmail OAuth (read, with optional send), with tokens encrypted at rest.
  - Sync, plus paste/import for users without Gmail.
  - Classification into 9 recruitment categories, and extraction of role, company, interview time and meeting link.
  - Summaries that leave out injected instructions, and an injection warning.
  - Reply drafts, which a person approves before they are sent.
  - Creating a requirement from an email.
  - Recruiter responses update matching applications to rejected, shortlisted or interview scheduled.
- **Files:** `agents/email_intel.py`, `services/{gmail,email_classifier,mailer,outbox}.py`, `api/routes/email.py`; frontend `inbox`.
- **Database changes:** `email_accounts`, `email_messages`, `email_drafts`, `email_templates`.
- **Integrations:** Gmail and SMTP are **implemented, not configured**. They need a Google OAuth client, with restricted-scope verification for public use, and SMTP credentials.
- **Tests:** `test_prompt_injection_detected`, `test_interview_email_classified`, `test_summary_never_repeats_injected_instructions`.
- **Remaining:** connect a real Gmail account once credentials exist, and Outlook/Microsoft Graph support.

## Phase 10: Recruitment CRM and placement tracking

- **Completed:**
  - Companies and HR contacts, with a do-not-contact status that is enforced when drafting and again at send time.
  - Contact history.
  - Pipeline board.
  - Interview management, including rescheduling.
  - Outreach and follow-up drafts, plus approval and sending.
  - Placement status per student.
  - Employer hiring history.
- **Files:** `api/routes/agency.py`, `services/outbox.py`; frontend `agency/{pipeline,interviews,companies,contacts}`, `employer/history`.
- **Database changes:** `hr_contacts`, plus the shortlist stages.
- **Integrations:** sending depends on SMTP or Gmail.
- **Tests:** the do-not-contact checks (outreach and follow-up are blocked), and the consent checks on employer-facing stages and interviews.
- **Remaining:** placement revenue and commission tracking.

## Phase 11: Career intelligence and interview preparation

- **Completed:**
  - Career report: role fit, skill demand counted from live postings, missing skills with learning resources and certifications, a 90-day roadmap, and portfolio projects.
  - Interview prep: technical, behavioural and HR question sets from a curated bank, mock answers with rubric feedback, and a readiness score.
- **Files:** `agents/career.py`, `services/career_data.py`; frontend `student/{career,interview-prep,interview-prep/[id],interviews}`.
- **Database changes:** `career_reports`, `interview_prep_sessions`.
- **Integrations:** AI feedback runs when the LLM is configured; the page shows whether feedback came from the rules or the AI.
- **Tests:** covered by the engine tests and checked in the browser.
- **Remaining:** voice-based mock interviews.

## Phase 12: Super admin, subscriptions and billing

- **Completed:**
  - Overview with system health and an honest integration status.
  - Users, and organisations (verify employers, suspend).
  - AI agents: enable or disable each agent and its AI layer, and view execution history.
  - Workflows: retry, cancel, view steps.
  - Job sources, broadcasts and the audit log.
  - Plans editor, subscriptions, payments, revenue and usage.
  - Razorpay order and verify flow, plus the webhook.
  - AI-credit metering, with HTTP 402 when credits run out.
- **Files:** `api/routes/{admin,billing}.py`, `services/payments.py`; frontend `admin/*`, `billing`.
- **Database changes:** `subscription_plans`, `subscriptions`, `payments`, `api_usage`, `agent_configs`.
- **Integrations:** Razorpay is **implemented, not configured**.
- **Tests:** `test_credits_exhaustion_returns_402`.
- **Remaining:** an end-to-end payment test with `rzp_test_` keys, plus invoices and GST receipts.

## Phase 13: Security testing, performance and production deployment

- **Completed in this phase:**
  - **Security review fixes:**
    - Consent is now enforced on employer-facing stages and interviews.
    - Do-not-contact is enforced.
    - Employer actions are blocked after consent is revoked.
    - Employer interview lists are redacted, and employer counts respect consent.
    - The admin organisation update uses a typed model.
    - Production refuses to start without a strong `JWT_SECRET` and a valid `ENCRYPTION_KEY`.
    - Integration status is reported honestly: "credentials set (not verified)", and web push "not implemented".
  - **Dockerfiles:** non-root, with healthchecks; the API image includes the embedding model.
  - **Compose:** health-gated startup, and a worker heartbeat healthcheck.
  - **`.env.example`** and the CI workflow.
  - **Browser pass:** all four portals, in light and dark mode, at desktop and 400px widths.
- **Files:** `backend/Dockerfile`, `frontend/Dockerfile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `core/config.py`, `api/routes/{employer,agency,admin}.py`, `services/{outbox,email_classifier}.py`, `agents/recruiting.py`, `docs/*`.
- **Database changes:** none.
- **Container verification:**
  - Both images were built and run on an isolated network, with production settings and the web proxy in front of the API.
  - The API is healthy, migrations and seed run, registration works, and the refresh cookie is `HttpOnly; Secure; SameSite=strict; Path=/api/auth`.
  - Refresh rotation works, and reusing a rotated token is rejected.
  - A resume uploaded through the web origin was processed by the containerised worker (26 skills extracted).
  - Without `ENCRYPTION_KEY`, the app refuses to start.
- **Performance:**
  - Interactive workflows have their own worker lane.
  - Claim, search and match queries are indexed.
  - Vector similarity runs in Postgres.
  - Embeddings run on the CPU, in-process.
  - No load test has been run yet (see Remaining).
- **Deployment and CI/CD (added after the phase):**
  - **Server stack** (`deploy/`): `compose.yml` runs registry images behind Caddy (automatic TLS), with a one-shot `migrate` service, Postgres and Redis on an internal network, and a Redis password. `deploy.sh` (pull, backup, migrate, start, smoke test, automatic rollback), `backup.sh`, `restore.sh` and `smoke.sh`. See [DEPLOYMENT.md](DEPLOYMENT.md).
  - **`app/migrate.py`:** migrations plus seed. It skips migrations when the database is newer than the image, so a rollback can start.
  - **Fixes found while building it:**
    - The browser opened the realtime websocket on port 8491, which is not reachable behind a proxy. Docker builds now use the page's own origin.
    - The local compose API didn't trust the proxy's `X-Forwarded-For`, so every user behind the web container shared one IP for the auth rate limit (10 per minute).
    - FastAPI 0.115 pinned Starlette 0.46.2, which has 7 published advisories. Upgraded to FastAPI 0.165 / Starlette 1.10.
    - The web image carried fixable Critical and High findings from the Node base image (zlib, OpenSSL, busybox, npm's `tar`). It now runs `apk upgrade` and drops npm, yarn and corepack.
  - **Workflows:**
    - `ci.yml` adds the extension end-to-end job and a production-stack smoke test.
    - New: `release.yml` (GHCR publish with provenance and SBOM, Grype gate, staging, then production with approval), `deploy.yml` (SSH deploy, also manual redeploy or rollback), `security.yml` (pip-audit, npm audit, CodeQL) and `dependabot.yml`.
    - Actions are pinned to commit SHAs. actionlint and shellcheck are clean, and every action input was checked against the pinned `action.yml`.
  - **Verified locally**, with a registry, a separate compose project and generated secrets:
    - A first deploy, an upgrade with a pre-deploy backup, a broken release rolled back automatically, and a manual `--rollback`.
    - A restore that removed a user created after the backup.
    - Postgres and Redis unreachable from the web and Caddy containers, with no internet access.
    - `Secure` refresh cookie, and a real browser receiving the websocket on the same origin.
    - The CI stack job's own scripts, extracted from `ci.yml`, pass.
    - Both images pass `grype --only-fixed --fail-on high`.
    - pip-audit and `npm audit` are clean.
- **Remaining:**
  - Load testing at the target user scale.
  - Push to GitHub and do the one-time setup in DEPLOYMENT.md (environments, deploy key, `DEPLOY_ENVIRONMENTS`). The workflows have not run on GitHub yet, because there is no remote.
  - Copy backups off the server (object storage), and decide on managed Postgres with point-in-time recovery for production.

## Phase 14: LinkedIn referrals, GitHub learning path and the InterviewForge practice area

- **Completed in this phase:**
  - **Referrals (student portal → Referrals):**
    - Import of LinkedIn's own `Connections.csv` export, with manual contacts, notes, do-not-contact flags, delete one and delete all.
    - Opportunities: matched, eligible jobs at companies where the student knows someone.
    - Per-job suggestions ranked by role closeness (same team family, recruiters, seniority), with the reasons shown.
    - The referral agent drafts the message from profile facts only. The student edits and approves. LinkedIn messages are copied and sent by the student; email requests go through the approved-email outbox.
    - Status tracking (sent, replied, referred, declined), one follow-up after 7 days (the worker's housekeeping flags it), and a "Find a referral" button on every job page.
    - Optional LinkedIn OpenID Connect sign-in confirms identity only.
  - **Learning (student portal → Learning):**
    - Connect GitHub with OAuth, or link a username (labelled unverified).
    - The learning agent analyses public repositories: languages, frameworks from manifests, and architecture and practice signals with file evidence.
    - 14 tracks (layered, modular monolith, clean/hexagonal, microservices, event-driven, CQRS/ES, serverless, real-time, micro-frontends, testing, delivery/IaC, observability, performance, API design). Each has when-to-use, trade-offs, concepts and a hands-on project in the student's own stack.
    - Tracks are ranked by how many of the student's top 60 matched jobs mention them, then by what is new to the student.
    - Live open-source examples from GitHub search, cached for a day.
  - **Interview prep:** InterviewForge is embedded as the "Practice area" tab, alongside the existing question sets.
    - Single sign-on with a 60-second single-use token, plus consent before an account is created or linked.
    - "Practise for one of my jobs" sends only that job's title, company and description to its job-description mode.
    - Sign-out ends both sessions.
  - **Settings → Connected accounts:** shows what is linked, what it is used for, and Disconnect (which deletes the token and the analysis).
  - **Admin → System health:** reports LinkedIn, GitHub, the GitHub token and InterviewForge. InterviewForge is a live probe, not "secret set".
- **Files:**
  - Backend: `models/network.py`, migration `c316759cb3c3`, `services/{linkedin,github,learning_catalog}.py`, `agents/{referral,learning}.py`, `api/routes/{connections,referrals,learning}.py`, `services/outbox.py`, `agents/orchestrator.py`, `worker.py`, `core/config.py`, `api/routes/admin.py`, `tests/test_network.py`.
  - Frontend: `student/{referrals,learning}/page.tsx`, `student/interview-prep/page.tsx`, `components/{forge,connections}.tsx`, `settings/page.tsx`, `student/jobs/[id]/page.tsx`, `shell/nav.ts`, `lib/auth.tsx`, `next.config.ts`.
  - InterviewForge: migration `003_talentpilot_sso.sql`, `routes/auth.ts` (`POST /api/auth/talentpilot`), `config.ts` (`TALENTPILOT_SSO_SECRET`, `COOKIE_PATH`), `lib/auth.ts`, `app.ts` (CORS origin compare), web base-path support (`vite.config.ts`, `main.tsx`, `lib/api.ts`, DSA data and Pyodide URLs), `Dockerfile`, `test/sso.test.ts`.
  - Deployment: `deploy/{compose.yml,Caddyfile,backup.sh,restore.sh,smoke.sh,.env.production.example}`, `docker-compose.yml`, `.env.example`, `scripts/dev.sh`, `.github/workflows/{ci,release,security}.yml`, `.github/dependabot.yml`.
- **Database changes:**
  - TalentPilot: `connected_accounts`, `network_contacts`, `referral_requests`.
  - InterviewForge: `users.talentpilot_sub` (unique).
- **Tests:**
  - Backend: 78 passed (ruff clean, `alembic check` clean).
  - InterviewForge server: 76 passed, including 3 single sign-on tests (consent for create and link, `/forge` cookie path, replay rejection, link only while signed in). Web: 10 passed.
  - Frontend: `tsc`, eslint (0 warnings) and `next build` pass. actionlint is clean.
- **Verified in the browser (local, a test student):**
  - Consent, then single sign-on, then the InterviewForge dashboard inside Interview prep.
  - Navigation under `/forge` (Study plan, DSA), and DSA data loading from `/forge/dsa-data/`.
  - The job picker lists applied and matched jobs (I didn't submit it, because it would replace that account's active study plan).
  - Imported a 4-person test CSV. "Stripe, Inc." merged with "Stripe"; "Metaverse Labs" didn't match "Meta".
  - Suggestions, then draft, approve, the LinkedIn hand-off dialog, and marked sent (no message was sent anywhere). Then deleted all test contacts.
  - Linked GitHub's public demo account `octocat`: 6 repositories analysed, track expanded, live examples loaded. Then disconnected.
  - Settings → Connected accounts.
- **Issues found and fixed during verification:**
  - The learning page suggested "CSS" as the stack for a project and used it for examples. Markup, style and shell languages are now excluded (regression test added).
  - The InterviewForge web app depended on React Router 6, which has 4 High advisories (open redirect in `<Link>`/`useNavigate`, among others). This matters now that it shares TalentPilot's origin. Upgraded to 7.18.7; `npm audit` is clean, and tests, build and in-browser navigation pass.
  - The InterviewForge image failed the release scan gate: Go 1.19 binaries from Debian's `docker.io`, npm's bundled `tar`, and outdated apt/zlib/pam. The engine packages are now optional (`WITH_DOCKER_CLI=0` for TalentPilot), with `apt-get upgrade` and npm removed. Grype `--only-fixed --fail-on high` passes.
  - Linking an existing InterviewForge account didn't ask for consent; now it does.
  - `scripts/dev.sh` backgrounded the wrong process for InterviewForge, so `restart` hung.
- **Not verified, needs credentials:**
  - LinkedIn OpenID Connect sign-in and GitHub OAuth sign-in. The code paths are tested with mocks, but no real app exists.
  - Sending an email referral through Gmail or SMTP.
  - The CI and Release workflows on GitHub (no remote yet).
- **Known limitations:**
  - LinkedIn provides no API for connections or messages, so referral messages are always sent by the student.
  - A username-linked GitHub account is unverified.
  - InterviewForge's AI features are off without its own Anthropic key (it falls back to its curated bank and rule-based grading), and its server-side code runner is disabled in TalentPilot deployments.

