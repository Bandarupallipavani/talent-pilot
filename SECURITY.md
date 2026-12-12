# Security

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use GitHub's private
[security advisory form](../../security/advisories/new) for this repository, with the steps to reproduce it and
its impact. We aim to acknowledge reports within 3 working days.

## Rules for contributors

### Secrets
- **Never commit a secret**, including API keys, OAuth client secrets, SMTP/app passwords, JWT/SSO/encryption keys
  and database passwords. Real values live only in `.env` (git-ignored) or in GitHub environment secrets.
- `.env.example` files hold **empty values or obvious placeholders** only (`change-me`, `JWT_SECRET=`).
- Tests generate credentials at runtime (`secrets.token_urlsafe`). Don't hardcode passwords, even fake ones.
- Install the pre-commit hook once (`pip install pre-commit && pre-commit install`). It runs gitleaks on every
  commit. CI also scans the full history (`Security / Secret scan`) and fails on any finding.
- **If a secret is committed, rotate it first.** Removing it from the code does not remove it from git history or
  from clones. Then remove it from the code, and close the scanner incident only after the old value is revoked.
- Backup restores (`env/`, `db/`, `storage.tgz`) contain production secrets and personal data. They are
  git-ignored; keep them out of the repository and delete them when you are done.

### Production configuration
The API refuses to start with `ENVIRONMENT=production` unless:
- `JWT_SECRET` is random and at least 32 characters, and `ENCRYPTION_KEY` is a valid Fernet key
- `DEBUG` is false
- `DATABASE_URL` does not use a development/default password
- `CORS_ORIGINS` lists explicit `https://` origins (no `*`)

### Code
- Every endpoint gets the principal from `app.core.deps`. Check role **and** organisation ownership before reading
  or changing a record; never trust an id from the request on its own.
- Validate input with Pydantic models (lengths, patterns, enums). Use the ORM or bound parameters, never string-built SQL.
- Passwords are hashed with Argon2 (`app.core.security`). OAuth tokens and other third-party credentials are
  encrypted at rest with `encrypt()`.
- Never log secrets, tokens, passwords or full resumes. Log ids and the request id.
- Uploads go through the existing size and type checks (and ClamAV when configured).
- Every outbound action (email, application, referral message) stays behind human approval.
- Dependabot, `pip-audit`/`npm audit` and CodeQL run in CI. Fix high or critical advisories before release.
