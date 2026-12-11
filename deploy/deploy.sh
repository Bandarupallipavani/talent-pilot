#!/usr/bin/env bash
# Deploy (or roll back to) a released image tag on this server.
#   ./deploy.sh sha-1a2b3c4      # what the CD workflow runs; any tag pushed to the registry works, e.g. v1.4.0
#   ./deploy.sh --rollback       # go back to the release before the current one
#
# Steps: pull images -> back up (unless SKIP_BACKUP=1) -> migrate + start (`docker compose up --wait`) -> smoke test.
# If the start or the smoke test fails, the previous tag is started again. Schema changes are not reverted
# (migrations are expand-then-contract, so the previous release runs on the newer schema); restore a backup with
# ./restore.sh if a release has to be undone completely.
set -euo pipefail
cd "$(dirname "$0")"
log() { echo "[deploy $(date -u +%H:%M:%S)] $*"; }
die() { echo "[deploy] ERROR: $*" >&2; exit 1; }
envval() { grep -E "^$1=" .env | tail -1 | cut -d= -f2- || true; }

[[ -f .env ]] || die "no .env here; copy .env.production.example to .env and fill it in"
[[ "$(stat -c %a .env)" =~ ^[64]00$ ]] || log "warning: .env is readable by other users; run: chmod 600 .env"
for k in IMAGE_PREFIX SITE_ADDRESS POSTGRES_PASSWORD REDIS_PASSWORD JWT_SECRET ENCRYPTION_KEY FRONTEND_URL; do
  [[ -n "$(envval "$k")" ]] || die "$k is empty in .env"
done

set_tag() {
  if grep -q '^TAG=' .env; then sed -i "s/^TAG=.*/TAG=$1/" .env; else echo "TAG=$1" >> .env; fi
}

CURRENT="$(envval TAG)"
if [[ "${1:-}" == "--rollback" ]]; then
  NEW="$(cat .previous-tag 2>/dev/null || true)"
  [[ -n "$NEW" ]] || die "no previous release recorded"
else
  NEW="${1:?usage: deploy.sh <image tag> | --rollback}"
fi
[[ "$NEW" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$ ]] || die "invalid image tag: $NEW"

log "deploying $NEW (current: ${CURRENT:-none})"
export TAG="$NEW"
docker compose pull --quiet

if [[ -n "$CURRENT" && "${SKIP_BACKUP:-0}" != 1 ]] && [[ -n "$(docker compose ps -q db 2>/dev/null)" ]]; then
  log "backing up before the release"
  ./backup.sh
fi

SMOKE_URL="${SMOKE_URL:-$(envval FRONTEND_URL)}"
start() {
  # `migrate` runs to completion first (the API depends on it); --wait blocks until every service is healthy.
  docker compose up -d --remove-orphans --wait --wait-timeout "${WAIT_TIMEOUT:-300}" && ./smoke.sh "$SMOKE_URL"
}

if start; then
  [[ -n "$CURRENT" && "$CURRENT" != "$NEW" ]] && echo "$CURRENT" > .previous-tag
  set_tag "$NEW"
  docker image prune -f --filter "until=168h" > /dev/null || true
  log "release $NEW is live"
  exit 0
fi

log "release $NEW failed; recent logs:"
docker compose logs --tail 40 migrate api worker web 2>&1 || true
if [[ -n "$CURRENT" && "$CURRENT" != "$NEW" ]]; then
  log "rolling back to $CURRENT"
  export TAG="$CURRENT"
  if start; then
    log "rolled back to $CURRENT"
  else
    log "rollback to $CURRENT also failed; check: docker compose ps && docker compose logs"
  fi
fi
exit 1
