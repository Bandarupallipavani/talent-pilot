# TalentPilot AI

Agentic recruitment and career platform with four portals:

- **Students:** resume intelligence, job matching, ATS optimisation, approved applications, career planning, referrals through their own LinkedIn network, a GitHub-aware learning path (architectures and engineering practices), and interview prep with the embedded InterviewForge practice area (mock interviews, study plan, DSA). Students are also protected and helped at the offer stage:
  - **Scam check:** job posts and recruiter emails are checked for fake-offer patterns (fees, UPI requests, lookalike or free-mail domains, no-interview offers), each warning explained.
  - **Offer analyzer:** splits an offer letter's CTC into what's actually paid monthly, estimates in-hand pay, and flags bonds, withheld certificates, long notice periods and bonus clawbacks.
  - **Skill evidence:** signed, publicly verifiable badges from completed InterviewForge assessments, shown to employers only when the student chooses and their consent is live.
  - **Eligibility checker:** reads campus-style cut-offs from postings (CGPA or percentage, 10th/12th marks, backlogs, batch, branch, education gap) and checks them against the student's academic details, filling gaps from the resume. Failed cut-offs count as mandatory gaps in matching.
  - **Interview playbooks:** students share an interview's rounds, topics, questions and tips (anonymised, contact details scrubbed, month only); each company gets a playbook of its usual process, most-asked topics and real questions, alongside the skills its postings require. Practice for a job at that company also covers those topics.
  - **Rejection debriefs:** every rejection (marked by the student or detected from a recruiter email) gets the most likely reasons, with evidence and confidence, from the match, ATS estimate, stage reached, practice and the company's playbook, plus a fix-it plan and patterns across all rejections. What the employer said, when added, takes priority.
  - **Deadline radar:** one timeline of application closing dates (including "last date to apply" read from postings), tests, interviews and inbox invites, offer accept-by and joining dates, and the student's own dates. Reminders go out 3 days and 1 day before, with a Monday summary and an .ics calendar export.
- **Placement agencies:** candidate matching, HR outreach and a consent-gated pipeline.
- **Employers:** requirements and candidates shared by agencies.
- **Super admin:** tenants, agents, workflows, sources, billing and audit.

Every agent has a deterministic engine. Claude is an optional layer, and its output is validated against the source documents.

> **Status:** the core platform runs end to end on a single machine and in Docker. Email delivery, Gmail, payments, the LLM layer, malware scanning and web push are implemented behind interfaces, but each needs credentials before it works. Without them it reports **not configured** and never claims to have acted. [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) has the setup steps.

## Quick start (Docker)

```bash
cp .env.example .env
# Required for ENVIRONMENT=production (the app refuses to start without them):
#   JWT_SECRET      python -c "import secrets; print(secrets.token_urlsafe(48))"
#   ENCRYPTION_KEY  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Set SUPERADMIN_PASSWORD, or read the generated one from `docker compose logs api` on first start.
docker compose --profile app up -d --build
```

| Service | URL |
|---|---|
| Web app (through the Caddy proxy) | http://localhost:3491 |
| API (direct, mainly for OAuth callbacks) | http://localhost:8491/api/health |

The browser only talks to one origin. Caddy sends `/api/*` and the realtime websocket to the API and everything else to the web app, so the httpOnly refresh cookie stays first-party. On start, the API container runs `python -m app.migrate`: migrations, then the idempotent seed (roles, plans, job sources, agent configs, email templates and the super admin).

## Deploying to servers

`deploy/` holds the production stack: pre-built images from GitHub Container Registry behind Caddy with automatic TLS, plus deploy (with automatic rollback), backup, restore and smoke-test scripts. GitHub Actions publishes and scans the images, deploys `main` to staging, and deploys version tags to production after approval. [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) covers the one-time server and GitHub setup, releasing, rollbacks and backups.

## Local development

You need Python 3.12 or newer, Node 24, and Docker for Postgres and Redis.

```bash
docker compose up -d db redis                     # pgvector Postgres on :55491, Redis on :63891
cd backend && python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/alembic upgrade head && .venv/bin/python -m app.seed
cd .. && scripts/dev.sh start                     # API on :8491 + worker (logs in backend/.run/)
cd frontend && npm ci && npm run dev              # web on :3491
```

`scripts/dev.sh start|stop|restart|status|logs [api|worker|forge]` manages the API and the worker. On stop, the worker finishes the workflows it is running before it exits.

**Interview practice area (InterviewForge).** Put `FORGE_SSO_SECRET=<random>` in `backend/.env`, and the same value as `TALENTPILOT_SSO_SECRET` in `interviewforge/server/.env`. Then `scripts/dev.sh start` also builds InterviewForge's web app for `/forge/` and runs it on :4600. Next.js proxies `/forge` to it, so it opens inside Interview prep. InterviewForge needs its own Postgres and Redis (`cd interviewforge && docker compose up -d`); see [interviewforge/README.md](interviewforge/README.md).

## Tests and checks

```bash
cd backend  && .venv/bin/ruff check app tests && .venv/bin/pytest -q && .venv/bin/alembic check
cd frontend && npx tsc --noEmit && npx eslint src --max-warnings=0 && npm run build
```

- **Backend:** 78 tests, in two groups:
  - Engine tests, which don't need a database.
  - API integration tests, which run against a throwaway `talentpilot_test` database and Redis DB 15, so they never touch development data.
- **What the tests cover:**
  - Student approval before any submission.
  - Consent before sharing, and revocation after sharing.
  - Tenant isolation.
  - Ineligible candidates never being advanced.
  - Do-not-contact.
  - Prompt-injection handling.
  - Refresh-token reuse detection.
  - Upload validation.
  - CSV formula neutralisation.
  - Credit exhaustion.
  - Referral drafts that need approval, do-not-contact, and connection-export parsing.
  - GitHub architecture detection (with false-positive cases) and learning-path ranking.
  - Practice-area single sign-on tokens.
- **InterviewForge:** `cd interviewforge/server && npm test` (76 tests, including single sign-on: consent, replay protection, safe account linking) and `cd interviewforge/web && npm test`.
- **Browser extension:** `extension/tests/e2e.js` runs the extension in Chromium against the running app (see [extension/README.md](extension/README.md)).
- **CI/CD:** `.github/workflows/` runs these checks plus the extension end-to-end test and a smoke test of the production stack on every pull request. It then publishes, scans and deploys releases. Weekly dependency audits and CodeQL run too. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md#ci-in-detail).

## Repository layout

```
backend/   FastAPI app, agents, worker, Alembic migrations, tests
frontend/  Next.js 16 app (App Router): student / agency / employer / admin portals
interviewforge/ Interview practice area (Express + React PWA), served under /forge with single sign-on from TalentPilot
extension/ Chrome extension that fills approved applications on employer forms (Greenhouse, Lever), plus its e2e test
deploy/    Production stack: compose.yml, Caddyfile, deploy/backup/restore/smoke scripts, .env.production.example
docs/      Architecture, deployment, integrations, roadmap, phase reports
scripts/   dev.sh — local process manager
docker-compose.yml, .env.example, .github/ (CI, release, deploy, security workflows; Dependabot)
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, agents, workflows, data model, security model.
- [Deployment and CI/CD](docs/DEPLOYMENT.md): servers, releases, rollbacks, backups and the workflows.
- [Integrations](docs/INTEGRATIONS.md): what each external service needs before it works.
- [Phase reports](docs/PHASE_REPORTS.md): what was built and verified in each phase, and the open issues.
- [Roadmap](docs/ROADMAP.md): what is next.

## Ground rules the platform enforces

- **No fabrication.** Resumes are tailored only from what the candidate's profile substantiates. Missing skills are reported as gaps; they are never added to the resume.
- **Scores are estimates.** ATS scores always carry a disclaimer, because they cannot predict any employer's proprietary ATS.
- **Human approval.** Nothing is submitted, sent or shared externally without explicit approval. After a student approves an application, the TalentPilot Chrome extension can fill the employer's form in the student's own browser, but the student always clicks Submit (and completes any CAPTCHA). See [extension/README.md](extension/README.md).
- **Consent.** Agencies need the student's consent to manage them. Employers see a candidate only while the student's consent to share is live, and revoking it hides the candidate again.
- **Untrusted input.** Resumes, job descriptions, emails and imported connection files are treated as data, never as instructions.
- **No platform workarounds.** LinkedIn gives apps no API for connections or messages, so TalentPilot doesn't scrape or automate LinkedIn. Students import their own data export and send referral messages themselves, after approving the agent's draft.
- **GitHub stays out of the resume.** What the learning agent finds in a student's repositories guides their learning only. It is never added to the resume or shown to employers.
- **Authorised sources only.** No scraping behind logins, no CAPTCHA bypass. LinkedIn is shown as partner-only.
