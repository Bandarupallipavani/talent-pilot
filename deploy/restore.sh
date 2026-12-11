#!/usr/bin/env bash
# Restore a backup made by backup.sh. This REPLACES the current database and stored files.
#   ./restore.sh backups/20261204T023000Z
# Needs the same ENCRYPTION_KEY in .env as when the backup was taken.
set -euo pipefail
cd "$(dirname "$0")"
SRC="${1:?usage: restore.sh <backup directory>}"
[[ -f "$SRC/db.dump" && -f "$SRC/storage.tgz" ]] || { echo "missing $SRC/db.dump or $SRC/storage.tgz" >&2; exit 1; }

read -r -p "Replace the current database and stored files with $SRC? Type 'restore' to continue: " answer
[[ "$answer" == restore ]] || { echo "aborted"; exit 1; }

# Stop everything that writes, keep the database running.
docker compose stop caddy web worker api forge
docker compose up -d db forge-db
docker compose exec -T db sh -c 'until pg_isready -U talentpilot -q; do sleep 1; done'

docker compose exec -T db psql -U talentpilot -d postgres -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS talentpilot WITH (FORCE)" -c "CREATE DATABASE talentpilot OWNER talentpilot"
docker compose exec -T db pg_restore -U talentpilot -d talentpilot --no-owner --exit-on-error < "$SRC/db.dump"

# InterviewForge database (backups made before it was added have no forge.dump; its data is then left as is).
if [[ -f "$SRC/forge.dump" ]]; then
  docker compose exec -T forge-db sh -c 'until pg_isready -U interviewforge -q; do sleep 1; done'
  docker compose exec -T forge-db psql -U interviewforge -d postgres -v ON_ERROR_STOP=1 \
    -c "DROP DATABASE IF EXISTS interviewforge WITH (FORCE)" -c "CREATE DATABASE interviewforge OWNER interviewforge"
  docker compose exec -T forge-db pg_restore -U interviewforge -d interviewforge --no-owner --exit-on-error < "$SRC/forge.dump"
fi

# Replace the storage volume's contents (run as root in a throwaway container from the API image).
docker compose run --rm --no-deps -T --user 0 --entrypoint sh api \
  -c 'find /data/storage -mindepth 1 -delete && tar -C /data -xzf - && chown -R 10001 /data/storage' < "$SRC/storage.tgz"

# Migrations run on start, so a backup from an older release is brought up to the deployed schema.
docker compose up -d --wait
echo "restored from $SRC"
