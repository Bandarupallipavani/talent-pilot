# Roadmap

The order follows what blocks a real launch first, then what extends the product.

## Before launch (operational, needs credentials or infrastructure)

1. **Turn on and verify the integrations.** Follow the checks in [INTEGRATIONS.md](INTEGRATIONS.md): SMTP first (invites and approved emails), then Razorpay with test keys, then Claude.
2. **Google OAuth verification** for the `gmail.readonly` and `gmail.send` restricted scopes, including the CASA assessment. Until it completes, Gmail works only for listed test users.
3. **Provision the servers.** `deploy/` has the Caddy (TLS) stack and the deploy, backup and restore scripts; follow [DEPLOYMENT.md](DEPLOYMENT.md). Still to decide: managed Postgres with point-in-time recovery, off-server copies of the backups, and a secrets manager for `JWT_SECRET` and `ENCRYPTION_KEY`.
4. **Load test.** Exercise the matching, job sync and dashboard endpoints at the target number of tenants, then tune the worker concurrency and the Postgres pool.
6. **LinkedIn and GitHub apps.** Create the LinkedIn app (Sign In with LinkedIn using OpenID Connect) and the GitHub OAuth app, register the production redirect URIs, and set a `GITHUB_TOKEN` for the API limit. See [INTEGRATIONS.md](INTEGRATIONS.md#linkedin-referrals).
7. **InterviewForge secrets.** Set `FORGE_SSO_SECRET` and the `FORGE_*` secrets, and back up `FORGE_DATA_ENCRYPTION_KEY` off the server.
5. **Push the repository to GitHub** so CI, Release and Security run. Then set up the `staging` and `production` environments and `DEPLOY_ENVIRONMENTS`, and protect `main` with the CI checks (see DEPLOYMENT.md).

## Next features

- **Background web push.** Add a service worker, store push subscriptions per device, and send through `pywebpush` with VAPID keys.
- **OCR for scanned resumes.** Today image-only PDFs are rejected with an explanation.
- **More authorised job sources:** Ashby and Workable public job boards, and Remotive or Arbeitnow once licences are in place.
- **Outlook / Microsoft Graph** support in the inbox, alongside Gmail.
- **Enterprise:** SSO/SAML, multi-factor authentication and SCIM provisioning.
- **Billing:** GST invoices and receipts, proration on plan changes, and dunning.
- **CRM:** placement revenue and commission tracking, and bulk resume import for agencies.
- **Interview prep:** company-specific question sets drawn from sources the agency has verified. Voice answers already exist in the embedded practice area (browser speech recognition); there is no server-side voice interviewer yet.
- **Practice area code runner:** a sandboxed runner that doesn't need the host Docker socket (for example gVisor or a separate runner host), so InterviewForge's server-side code execution can be turned on in TalentPilot deployments.
- **Referrals:** a reminder digest of follow-ups due, and referral outcomes in the career report.
- **Learning:** private-repository analysis behind an explicit extra consent (needs the `repo` scope), and progress tracking per track.

## Deliberately not planned

- Submitting applications on third-party job sites on a student's behalf, scraping sites behind a login, or bypassing CAPTCHAs. Students keep applying on employer sites through the guided flow.
- LinkedIn job data without LinkedIn partner approval.
- Reading LinkedIn connections, sending LinkedIn messages or invitations, or automating linkedin.com in any way. LinkedIn offers no such API to ordinary apps, and its terms forbid automation. Referrals stay student-sent.
