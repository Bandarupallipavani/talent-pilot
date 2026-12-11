# Deployment and CI/CD

TalentPilot ships as two Docker images (`talentpilot-api`, which also runs the worker, and `talentpilot-web`) and one compose file for servers, [`deploy/compose.yml`](../deploy/compose.yml). GitHub Actions tests every change, publishes the images to GitHub Container Registry (GHCR) and deploys them to your servers over SSH.

```
pull request ─▶ CI ─────────────────────────────────────────────────────────────▶ merge allowed
push to main ─▶ CI ─▶ publish images (sha-abc1234) ─▶ scan ─▶ staging
tag v1.4.0   ─▶ CI ─▶ publish images (v1.4.0)      ─▶ scan ─▶ staging ─▶ approval ─▶ production
```

## What runs on a server

| Service | Image | Network | Notes |
|---|---|---|---|
| `caddy` | `caddy:2-alpine` | edge | The only published ports (80, 443). Gets and renews the TLS certificate. `/api/*` and the websocket go to `api`, `/forge/*` to `forge` (prefix stripped), everything else to `web`. |
| `web` | `talentpilot-web` | edge | Next.js standalone server, non-root, no npm in the image. |
| `api` | `talentpilot-api` | edge + data | uvicorn. Trusts `X-Forwarded-For` from Caddy, so rate limits and audit logs see real client IPs. |
| `worker` | `talentpilot-api` | edge + data | Agents and workflows. Drains in-flight work for up to 120 s on shutdown. |
| `migrate` | `talentpilot-api` | data | Runs once per start: `python -m app.migrate` (Alembic, then the idempotent seed). The API starts only after it succeeds. |
| `db` | `pgvector/pgvector:pg16` | data | |
| `redis` | `redis:7-alpine` | data | Password required. InterviewForge uses logical DB 1. |
| `forge` | `interviewforge` | edge + data | InterviewForge, the interview practice area at `/forge`. Built with `VITE_BASE=/forge/` and `WITH_DOCKER_CLI=0`; runs as user `node`; server-side code runner disabled. Single sign-on from TalentPilot with `FORGE_SSO_SECRET`. Runs its own migrations on start. |
| `forge-db` | `pgvector/pgvector:pg17` | data | InterviewForge's database. |

The `data` network is `internal`: Postgres and Redis have no route to the internet and can't be reached from Caddy or the web container. Logs rotate at 10 MB × 5 files per container.

## One-time setup

### 1. Server

Any Linux host with Docker Engine and the compose plugin (2 vCPU and 4 GB RAM is a reasonable start; the embedding model needs about 1 GB).

```bash
sudo adduser --disabled-password deploy && sudo usermod -aG docker deploy
sudo mkdir -p /opt/talentpilot && sudo chown deploy: /opt/talentpilot
# Firewall: allow 22 (from where you deploy), 80 and 443 (TCP), 443/udp for HTTP/3.
```

Point the domain's DNS A/AAAA record at the server before the first deploy; Caddy needs it to obtain the certificate.

As the `deploy` user, put the configuration in place:

```bash
cd /opt/talentpilot
# copy deploy/.env.production.example here as .env (the Deploy workflow also copies the example on every run)
chmod 600 .env && nano .env
```

Fill in `IMAGE_PREFIX` (`ghcr.io/<your github owner>`, lowercase), `SITE_ADDRESS`, `FRONTEND_URL`, `CORS_ORIGINS`, `GOOGLE_REDIRECT_URI`, the four secrets and the four `FORGE_*` secrets (InterviewForge). The commands to generate each secret are in the file. **Store `ENCRYPTION_KEY` somewhere other than this server too:** resumes and OAuth tokens are encrypted with it, and backups can't be read without it.

### 2. Deploy key

On your machine (not the server):

```bash
ssh-keygen -t ed25519 -N "" -C talentpilot-deploy -f talentpilot_deploy
ssh-copy-id -i talentpilot_deploy.pub deploy@<server>
ssh-keyscan -H <server>            # add -p <port> if SSH is not on 22
```

### 3. GitHub

1. **Environments** (Settings → Environments): create `staging` and `production`.
   - For each, add the variables `DEPLOY_HOST`, `DEPLOY_USER` and `APP_URL` (for example `https://app.example.com`). `DEPLOY_PORT` (default 22) and `DEPLOY_PATH` (default `/opt/talentpilot`) are optional.
   - For each, add the secrets `DEPLOY_SSH_KEY` (the private key file's contents) and `DEPLOY_KNOWN_HOSTS` (the `ssh-keyscan` output).
   - On `production`, add **Required reviewers** and limit deployments to tags matching `v*`.
2. **Repository variable** `DEPLOY_ENVIRONMENTS`: `staging`, `production` or `staging,production`. Until it is set, the pipeline publishes images but deploys nothing (the deploy jobs show as skipped).
3. **Branch protection** on `main`: require the CI checks (Backend, Frontend, End-to-end, Docker images + production stack smoke test) and the Security dependency audit.
4. **Packages:** after the first publish, the images are private by default. Servers pull them with the deploy job's short-lived token, so they can stay private.
5. **Code scanning** (the CodeQL job) needs a public repository or GitHub Advanced Security. Without either, that job fails at upload; remove it from `security.yml` if you don't have code scanning.

## Releasing

- **Staging:** merge to `main`. The Release workflow runs CI again on the merged commit, publishes `sha-<commit>` images, scans them and deploys them to staging.
- **Production:** tag a commit that is on `main` and push the tag:

  ```bash
  git tag v1.4.0 && git push origin v1.4.0
  ```

  The images are published as `v1.4.0` and `1.4`, deployed to staging, and then wait for a reviewer to approve the `production` deployment.
- **Redeploy or roll back** to any published tag: Actions → **Deploy** → Run workflow → choose the environment and the tag. For `production`, pick a version tag under "Use workflow from", because the environment only accepts deployments from `v*` tags.

Each deploy runs [`deploy/deploy.sh`](../deploy/deploy.sh) on the server:

1. Pull the images for the tag.
2. Back up the database and stored files (`SKIP_BACKUP=1` skips this).
3. `docker compose up --wait`: run migrations, then start everything and wait until every healthcheck passes.
4. Run [`deploy/smoke.sh`](../deploy/smoke.sh) against `FRONTEND_URL`:
   - API, database and Redis health;
   - the web app serves `/login`;
   - the websocket upgrades on `/api/ws`;
   - with `SMOKE_EMAIL` and `SMOKE_PASSWORD` set, sign-in and the worker heartbeat.
5. If step 3 or 4 fails, start the previous release again and exit with an error.

After a successful deploy, the workflow runs the smoke test again from GitHub's network against `APP_URL`, which also checks DNS and TLS.

### Images and scanning

- **Tags:** `sha-<7 chars>` on every publish (immutable; this is what staging runs), `main` for the latest main build, and `vX.Y.Z` plus `X.Y` for version tags.
- **Build:** images are built with BuildKit provenance (`mode=max`) and an SBOM attached in the registry.
- **Scan:** all three images (`talentpilot-api`, `talentpilot-web`, `interviewforge`) are scanned with Grype after the push. A High or Critical vulnerability that already has a fix stops the release before any deploy. The web image runs `apk upgrade` and drops npm/yarn, which removed every High and Critical finding from the Node base image at the time of writing. The InterviewForge image does the same (`apt-get upgrade`, npm removed) and leaves out the Docker engine packages, which accounted for most of its findings.

### Migrations and rollbacks

`python -m app.migrate` applies pending migrations, then the seed. If the database is already at a revision the image doesn't know, it skips the migrations with a warning instead of failing. That is the situation right after rolling back to an older image, so a rollback can always start.

Rolling back does **not** reverse schema changes, so migrations must be written expand-then-contract:

- add columns and tables in one release;
- switch the code to them;
- drop the old ones in a later release.

To undo a release completely, restore the backup that `deploy.sh` took before it (below).

## Backups and restore

`deploy.sh` backs up before every deploy. Schedule a daily backup as well:

```bash
crontab -e
30 2 * * *  cd /opt/talentpilot && ./backup.sh >> backups/backup.log 2>&1
```

- Each backup is `backups/<UTC timestamp>/db.dump` (a `pg_dump` custom-format dump, checked with `pg_restore --list`) plus `storage.tgz` (uploaded resumes and generated files) and `forge.dump` (the InterviewForge database).
- Backups older than `BACKUP_KEEP_DAYS` (14) are deleted.
- **Copy backups off the server** (object storage or another host). A backup that only lives on the server is lost with the server.

To restore (this replaces the current data, and asks you to type `restore` first):

```bash
cd /opt/talentpilot && ./restore.sh backups/20261204T023000Z
```

It stops the app, recreates the database from the dump, replaces the stored files, then starts everything and runs migrations. You need the same `ENCRYPTION_KEY` (and `FORGE_DATA_ENCRYPTION_KEY`) as when the backup was taken. Backups made before InterviewForge was added have no `forge.dump`; its database is then left unchanged.

## Operating

```bash
cd /opt/talentpilot
docker compose ps                         # status and health
docker compose logs -f api worker         # logs (JSON from Caddy, text from the app)
./deploy.sh --rollback                    # back to the release before the current one
./smoke.sh https://app.example.com        # health check
docker compose exec db psql -U talentpilot talentpilot
```

The super admin is created on the first deploy from `SUPERADMIN_EMAIL` and `SUPERADMIN_PASSWORD`. If the password is empty, a random one is printed once in `docker compose logs migrate`.

## CI in detail

| Workflow | When | What |
|---|---|---|
| `ci.yml` | Pull requests; called by `release.yml` | **Backend:** ruff, migrations via `python -m app.migrate`, `alembic check`, pytest (Postgres + Redis services). **Frontend:** `tsc`, eslint, `next build`. **End-to-end:** starts the API, worker and web app, then runs the browser extension in Chromium against local Greenhouse/Lever replicas (`extension/tests/e2e.js`; screenshots uploaded as an artifact). **InterviewForge:** server `tsc` and tests (Postgres 17 + Redis services, AI off), web tests and a `/forge/` build. **Stack:** builds the three images and starts `deploy/compose.yml` with production settings (random secrets, Caddy on plain HTTP), runs `smoke.sh` with sign-in (including the `/forge` health and base-path checks), and takes a backup. |
| `release.yml` | Push to `main`, tags `v*.*.*` | CI, then publish and scan images, then the staging and production deploys. |
| `deploy.yml` | Called by `release.yml`; manual | Checks the images exist, copies `deploy/` files (never `.env`), runs `deploy.sh` over SSH, smoke-tests `APP_URL`. One deploy per environment at a time. |
| `security.yml` | Pull requests, `main`, weekly | `pip-audit` on the backend requirements, `npm audit` on the runtime dependencies of the web app and of InterviewForge (it shares the origin), CodeQL (Python, TypeScript, workflows). |
| `dependabot.yml` | Weekly | Update PRs for pip, npm, base images, compose images and the pinned actions. |

Third-party actions are pinned to full commit SHAs (with the version in a comment). Dependabot keeps the pins up to date.

## Running the production stack locally

The local `docker-compose.yml` (`docker compose --profile app up -d --build`) builds the images from source and puts the same Caddy configuration in front on `http://localhost:3491`. To try `deploy/compose.yml` itself, use a separate project name so it can't touch your development containers or volumes:

```bash
cd deploy && cp .env.production.example .env   # SITE_ADDRESS=:80, HTTP_PORT=127.0.0.1:8591, FRONTEND_URL=http://127.0.0.1:8591
COMPOSE_PROJECT_NAME=tp-local ./deploy.sh <tag>
```
