# External integrations

Every integration below is optional. When its credentials are missing, the platform keeps working, the feature reports **not configured** to users and admins, and nothing pretends to have happened. For example, an approved email gets the status `not_configured` and is not sent.

**Admin → Platform overview → System health** shows the state of each integration:
- `not configured` / `not implemented`: no credentials, or no code path yet.
- `credentials set (not verified)`: keys are present, but nothing has proven them yet. Check them with the test listed below before you rely on the integration.

| Integration | Status in this build | What you need to provide |
|---|---|---|
| Claude (LLM layer) | Implemented; off without a key | `ANTHROPIC_API_KEY` |
| Local embeddings | **Operational** (CPU, no external calls) | Nothing; the model is baked into the API image |
| SMTP email | Implemented; off without a host | SMTP host and credentials |
| Gmail inbox (read and send) | Implemented; off without an OAuth client | Google Cloud OAuth client, plus Google verification for restricted scopes |
| Razorpay payments | Implemented; off without keys | Razorpay key ID, secret and webhook secret |
| ClamAV malware scan | Implemented; off without an address | A running `clamd` |
| Web push (app closed) | **Not implemented** | Not applicable yet; see below |
| Greenhouse / Lever job boards | **Operational** (public employer APIs) | Nothing; add employer board tokens at Admin → Job sources |
| Remotive / Arbeitnow | Implemented; **disabled by default** for licensing reasons | A licence or agreement with the provider |
| LinkedIn Jobs | Interface only; **not operational** | LinkedIn partner approval |
| LinkedIn sign-in (referrals) | Implemented; off without an app. **Identity only** | LinkedIn developer app with "Sign In with LinkedIn using OpenID Connect" |
| LinkedIn connections and messaging | **Not available from LinkedIn**; replaced by the student's `Connections.csv` export and student-sent messages | Nothing |
| GitHub (learning page) | Implemented. Username link and public-repo analysis **verified live** against api.github.com; OAuth sign-in off without an app | GitHub OAuth app; optional `GITHUB_TOKEN` |
| InterviewForge practice area (`/forge`) | Implemented; SSO and embedding verified locally | `FORGE_SSO_SECRET` (and the forge service in production) |

---

## Claude (Anthropic API)

- **What it does:** it adds an AI layer on top of the deterministic engines: resume enrichment, JD analysis, cover letters, email drafting and interview feedback.
- **Validation:** its output is checked against the source documents. For example, an extracted skill must come with a quote that occurs in the resume.
- **Untrusted input:** all third-party text goes inside `<untrusted_document>` tags, with instructions to treat it as data only.
- **Configure:**
  - Set `ANTHROPIC_API_KEY`.
  - `LLM_MODEL` defaults to `claude-opus-5-5`.
  - Admins can switch the AI layer on and off for each agent at **Admin → AI agents**.
- **Verify:**
  1. Regenerate a career report, or reprocess a resume.
  2. At **Admin → AI agents → executions**, the run should show method `hybrid` or `llm`, along with its token counts.
- **Cost control:** each LLM call is metered in `api_usage` and spends AI credits from the organisation's plan. When credits run out, the API returns HTTP 402.

## Local open-source model (Ollama or an OpenAI-compatible server)

Instead of Claude, both TalentPilot and InterviewForge can use a model that runs on your own hardware, so resumes,
job descriptions and interview answers never leave your machine or network.

| Setting | TalentPilot (`backend/.env`) | InterviewForge (`interviewforge/server/.env`) |
|---|---|---|
| Provider | `LLM_PROVIDER=ollama` | `AI_PROVIDER=ollama` |
| Server | `LOCAL_LLM_URL=http://127.0.0.1:11434` | same |
| Model | `LOCAL_LLM_MODEL=qwen2.5:14b` | same |
| Context (tokens) | `LOCAL_LLM_CONTEXT=16384` | same |

- **Ollama:** `ollama pull qwen2.5:14b`. At 16k context it needs about 12 GB of GPU memory. On smaller GPUs or CPU-only
  machines, use `gemma3:4b` with `LOCAL_LLM_CONTEXT=8192`.
- **llama.cpp server, vLLM, LM Studio:** set the provider to `openai_compatible`, point `LOCAL_LLM_URL` at the base URL
  ending in `/v1`, and set `LOCAL_LLM_API_KEY` if the server requires one. Set the context size on the server itself.
- **Output is held to the expected format.** Output is constrained to the expected JSON schema during generation, and
  it is checked again afterwards. The same rules apply as with Claude: the AI can't add skills or facts that aren't in
  the resume or job description, and prompts mark third-party text as data, not instructions.
- **Automatic fallback.** A prompt that won't fit the context window is never sent, because Ollama would silently cut
  off its beginning. Truncated or invalid answers and an unreachable server are treated the same way. In each case the
  feature falls back to the rule-based engines or the curated question bank.
- **Expect lower quality and speed than Claude.** On an RTX 2000 Ada (16 GB), `qwen2.5:14b` parses a resume in about
  13 s and grades an interview answer in about 25 s. Its output is less thorough than Claude's.

## SMTP email

- **What it does:** it delivers emails that a person has approved (HR outreach, follow-ups, student emails), invite emails, and copies of high-priority notifications.
- **Configure:** set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` and `SMTP_STARTTLS`. Use a transactional email provider with SPF, DKIM and DMARC set up for the `SMTP_FROM` domain.
- **Verify:** invite a student from the agency portal. The draft's status should move from `approved` to `sent`. If it fails, the draft says why.
- **Without SMTP:**
  - The invite dialog shows the invite link, so it can be shared by hand.
  - Approved drafts are recorded with the status `not_configured`.

## Gmail inbox (Google OAuth)

- **What it does:** it reads recent recruitment email (`gmail.readonly`). If the user opts in, it sends approved replies from their own mailbox (`gmail.send`).
- **Storage:** tokens are stored encrypted with `ENCRYPTION_KEY`.
- **Configure:**
  1. In Google Cloud Console, create an OAuth client of type **Web application**.
  2. Add the authorised redirect URI exactly as `GOOGLE_REDIRECT_URI`. The default is `http://localhost:8491/api/email/oauth/google/callback`; in production, use your public API origin.
  3. Set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`.
  4. On the OAuth consent screen, add the scopes `openid`, `email`, `gmail.readonly` and, optionally, `gmail.send`.
- **Google verification:** `gmail.readonly` and `gmail.send` are **restricted scopes**.
  - While the app is in *Testing* mode, only the listed test users (up to 100) can connect.
  - Production use by the public requires Google's OAuth verification, including a CASA security assessment.
  - Plan for this before launch.
- **Without it:** users can still paste or import emails into the inbox, and classification, extraction, summaries and drafts all work.

## Razorpay payments

- **What it does:** it lets users buy paid plans.
- **Flow:**
  1. The server creates an order.
  2. Razorpay Checkout runs in the browser.
  3. The server verifies the signature (`POST /api/billing/verify`).
  4. The webhook acts as a backup confirmation.
- **Configure:**
  1. Set `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`. Use `rzp_test_…` keys first.
  2. In the Razorpay dashboard, add a webhook pointing at `https://<api-origin>/api/billing/webhook/razorpay` with the events `payment.captured` and `payment.failed`.
  3. Put that webhook's secret in `RAZORPAY_WEBHOOK_SECRET`.
- **Verify:** with test keys, buy *Student Pro* using a Razorpay test card. The payment should appear at **Admin → Plans & revenue → Payments**, and the subscription should switch plans.
- **Note:** plan prices are stored in paise (minor units, INR).

## ClamAV

- **What it does:** it scans uploaded resumes for malware. Without it, uploads still go through the built-in checks: magic bytes, type allow-list, size limit, and rejection of macro-enabled or encrypted documents.
- **Configure:** run `clamd` (for example the `clamav/clamav` image) and set `CLAMAV_ADDRESS=host:3310`.
- **Verify:** append the EICAR test string to the end of a small valid PDF and upload it; it must be rejected, with ClamAV named as the reason. (A file that only contains the EICAR string is rejected earlier by the magic-byte check, so it doesn't test ClamAV.)

## Web push (VAPID)

- **What works today:**
  - Notifications arrive in the app in real time over WebSocket.
  - If the user allows it at **Settings → Notifications**, browser notifications show while a TalentPilot tab is open.
  - High-priority items are also emailed when SMTP is configured.
- **What is missing:** background push while the app is closed is **not implemented**. That would need a service worker, push subscriptions stored per device, and a server-side sender such as `pywebpush`.
- **The VAPID keys:** `VAPID_PUBLIC_KEY` and `VAPID_PRIVATE_KEY` are reserved for that work. Setting them changes nothing today, and the health panel says so.

## Job sources

| Source | Basis | Default |
|---|---|---|
| Greenhouse Job Board API | Public API that each employer publishes so its openings can be displayed | Enabled for the seeded boards; add more at **Admin → Job sources** using the employer's board token |
| Lever Postings API | Public API that each employer publishes | Enabled for the seeded boards |
| Remotive | Public API whose terms require attribution, a link back to Remotive, no sign-up gating, and a low request rate. Commercial redistribution needs Remotive's permission | **Disabled** |
| Arbeitnow | Free for non-commercial use; commercial use needs an agreement with Arbeitnow | **Disabled** |
| LinkedIn | Job data is only available to approved LinkedIn partners (Talent Solutions). The connector raises a clear error and is never reported as working | **Disabled**; interface only |

The platform does not scrape pages that need a login, does not bypass CAPTCHAs or rate limits, and does not submit applications on job sites itself. Students apply on the employer's own page, after approving the prepared application in TalentPilot.

## LinkedIn (referrals)

- **What it does:** "Sign In with LinkedIn using OpenID Connect" confirms which LinkedIn member the student is (name, email and picture from `/v2/userinfo`).
- **What it does not do, and why:** LinkedIn gives apps no API to read a member's connections or to send messages; those APIs are limited to approved partners. Scraping or automating linkedin.com is against its User Agreement. TalentPilot does neither.
  - Students import their connections from LinkedIn's own data export: Settings & Privacy → Data privacy → Get a copy of your data → Connections → `Connections.csv`.
  - The referral agent drafts the message and the student approves it. The student sends LinkedIn messages themselves: the page copies the text and opens the profile. Email requests, for contacts whose address is in the export, are sent through the approved-email outbox (Gmail send or SMTP).
- **Configure:**
  1. At linkedin.com/developers, create an app and add the product **Sign In with LinkedIn using OpenID Connect**.
  2. Under Auth, add the redirect URL exactly as `LINKEDIN_REDIRECT_URI`. The default is `http://localhost:3491/api/connections/linkedin/callback`; in production use `https://<your domain>/api/connections/linkedin/callback`.
  3. Set `LINKEDIN_CLIENT_ID` and `LINKEDIN_CLIENT_SECRET`.
- **Test:** Referrals → Sign in with LinkedIn. You should come back to the Referrals page with your name shown.
- **Without it:** the import, suggestions, drafts and tracking all work. Only the identity confirmation is missing.

## GitHub (learning page)

- **What it does:** reads public repositories (never private code, never writes) to show which architectures and practices the student's code already has, and to suggest real open-source examples.
- **Configure sign-in (optional):**
  1. GitHub → Settings → Developer settings → OAuth Apps → New.
  2. Set the callback URL to `GITHUB_REDIRECT_URI`. The default is `http://localhost:3491/api/connections/github/callback`.
  3. Set `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`. The only scope requested is `read:user`.
- **Server token (recommended):** without `GITHUB_TOKEN`, GitHub allows 60 API requests per hour per server IP. One analysis uses about 25. Use a fine-grained token with no repository access (public data only), which raises the limit to 5,000 per hour.
- **Without sign-in:** students can link a username. The account is then labelled unverified, because a username doesn't prove ownership.
- **Test:** Learning → link a username or connect. Within a minute the panel shows languages and frameworks, and tracks show "Seen in your code" with file evidence where it applies.

## InterviewForge practice area (`/forge`)

- **What it is:** InterviewForge runs as its own service and is embedded in **Interview prep**. It provides multi-round mock interviews, a study plan, subject tests and in-browser DSA practice.
- **Configure:**
  1. Generate one secret (`python -c "import secrets; print(secrets.token_urlsafe(48))"`). Set it as `FORGE_SSO_SECRET` for TalentPilot and as `TALENTPILOT_SSO_SECRET` for InterviewForge.
  2. Production: set `FORGE_DB_PASSWORD`, `FORGE_JWT_SECRET` and `FORGE_DATA_ENCRYPTION_KEY` (64 hex characters) in `deploy/.env`. The `forge` service starts with the stack. `FORGE_ANTHROPIC_API_KEY` is optional; without it InterviewForge uses its curated question bank and rule-based grading.
  3. Local development: `scripts/dev.sh start` also runs InterviewForge on :4600, built for `/forge/`, when `backend/.env` has `FORGE_SSO_SECRET`. Next.js proxies `/forge` to it (`FORGE_URL`).
- **Code runner:** InterviewForge's server-side runner needs the Docker socket, which would give an internet-facing container root on the host. It is disabled in TalentPilot's deployment. DSA practice runs in the browser (Pyodide).
- **Test:** Interview prep → tick the consent box → Open the practice area. The frame shows the InterviewForge dashboard, and Admin → System health shows `interviewforge: ok (reachable; SSO not verified)`.

## Production checklist

- [ ] `ENVIRONMENT=production`, a strong `JWT_SECRET`, and a Fernet `ENCRYPTION_KEY`. The app refuses to start without them.
- [ ] Back up `ENCRYPTION_KEY`. Without it, stored resumes and OAuth tokens can't be decrypted.
- [ ] TLS-terminating reverse proxy in front of the web app (and in front of the API's OAuth callback and webhook paths). Refresh cookies are `Secure`.
- [ ] `FRONTEND_URL`, `CORS_ORIGINS` and `GOOGLE_REDIRECT_URI` set to the public origins.
- [ ] `SUPERADMIN_PASSWORD` set, or the generated one rotated after first sign-in.
- [ ] Postgres backups, and a persistent volume for `/data/storage`, shared by the API and the worker.
- [ ] `FORGE_SSO_SECRET` and the `FORGE_*` secrets set; `FORGE_DATA_ENCRYPTION_KEY` backed up off the server (InterviewForge's stored resumes and job descriptions can't be read without it).
- [ ] LinkedIn and GitHub redirect URIs registered with the public origin, if those sign-ins are enabled.
- [ ] Each integration you enable checked with the test in its section above.
