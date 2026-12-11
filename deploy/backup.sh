#!/usr/bin/env bash
# Back up the database, the uploaded-file storage (resumes, generated PDFs) and the InterviewForge database.
#   ./backup.sh            # writes $BACKUP_DIR/<timestamp>/{db.dump,storage.tgz,forge.dump} and prunes old backups
# Cron example (daily 02:30):  30 2 * * *  cd /opt/talentpilot && ./backup.sh >> backups/backup.log 2>&1
#
# Works against the production stack (deploy/compose.yml) and against a development machine where only
# `db` and `redis` run: each part is skipped, with a warning, when its service is not up. The database
# dump is mandatory -- if that fails the script fails, so a silent empty backup is impossible.
#
# Stored files are encrypted with ENCRYPTION_KEY (InterviewForge data with FORGE_DATA_ENCRYPTION_KEY), which are NOT in the backup: keep the key somewhere else too,
# or the storage archive cannot be read after a restore. Copy backups off this server (object storage, another host).
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
# .env is not shell syntax (values may contain spaces and <>), so read single keys instead of sourcing it.
envval() { [[ -f .env ]] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- || true; }
DIR="${BACKUP_DIR:-$(envval BACKUP_DIR)}"; DIR="${DIR:-./backups}"
KEEP="${BACKUP_KEEP_DAYS:-$(envval BACKUP_KEEP_DAYS)}"; KEEP="${KEEP:-14}"
ts=$(date -u +%Y%m%dT%H%M%SZ)
out="$DIR/$ts"
mkdir -p "$out"
chmod 700 "$DIR"

warn() { echo "backup: WARNING: $*" >&2; }

# The stack may be the production one (deploy/compose.yml, this directory) or the
# development one (docker-compose.yml at the repo root). Use whichever has 'db' up.
STACK="$PWD"
if [[ -z "$(docker compose ps -q db 2>/dev/null)" ]] && [[ -n "$(cd "$ROOT" && docker compose ps -q db 2>/dev/null)" ]]; then
  STACK="$ROOT"
fi
dc() { (cd "$STACK" && docker compose "$@"); }
# True when the named compose service has a running container.
up() { [[ -n "$(dc ps -q "$1" 2>/dev/null)" ]]; }

# --- database (mandatory) ---------------------------------------------------
# Custom-format dump: compressed, and restorable table by table with pg_restore.
up db || { echo "backup: FATAL: the 'db' service is not running" >&2; exit 1; }
dc exec -T db pg_dump -U talentpilot -d talentpilot -Fc > "$out/db.dump"
dc exec -T db pg_restore --list < "$out/db.dump" > /dev/null   # fails if the dump is unreadable

# --- uploaded files ---------------------------------------------------------
# In production the API container mounts the storage volume at /data/storage. On a development
# machine the API runs on the host and writes backend/storage directly.
if up api; then
  dc exec -T api tar -C /data -czf - storage > "$out/storage.tgz"
  tar -tzf "$out/storage.tgz" > /dev/null
elif [[ -d "$ROOT/backend/storage" ]]; then
  tar -C "$ROOT/backend" -czf "$out/storage.tgz" storage
  tar -tzf "$out/storage.tgz" > /dev/null
else
  warn "no storage found (api container down and backend/storage absent) -- skipping storage.tgz"
fi

# --- InterviewForge database ------------------------------------------------
# Its own database: the 'forge-db' service in production, or the standalone
# interviewforge compose project (container interviewforge-db) in development.
if up forge-db; then
  dc exec -T forge-db pg_dump -U interviewforge -d interviewforge -Fc > "$out/forge.dump"
  dc exec -T forge-db pg_restore --list < "$out/forge.dump" > /dev/null
elif docker ps --format '{{.Names}}' | grep -qx interviewforge-db; then
  docker exec -i interviewforge-db pg_dump -U interviewforge -d interviewforge -Fc > "$out/forge.dump"
  docker exec -i interviewforge-db pg_restore --list < "$out/forge.dump" > /dev/null
else
  warn "InterviewForge database not running -- skipping forge.dump"
fi

chmod 600 "$out"/*
echo "backup written: $out ($(du -sh "$out" | cut -f1))"

find "$DIR" -mindepth 1 -maxdepth 1 -type d -name '20*Z' -mtime +"$KEEP" -print -exec rm -rf {} +
