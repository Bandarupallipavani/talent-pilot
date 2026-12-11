#!/usr/bin/env bash
# Back up the database, the uploaded-file storage (resumes, generated PDFs) and the InterviewForge database.
#   ./backup.sh            # writes $BACKUP_DIR/<timestamp>/{db.dump,storage.tgz,forge.dump} and prunes old backups
# Cron example (daily 02:30):  30 2 * * *  cd /opt/talentpilot && ./backup.sh >> backups/backup.log 2>&1
#
# Stored files are encrypted with ENCRYPTION_KEY (InterviewForge data with FORGE_DATA_ENCRYPTION_KEY), which are NOT in the backup: keep the key somewhere else too,
# or the storage archive cannot be read after a restore. Copy backups off this server (object storage, another host).
set -euo pipefail
cd "$(dirname "$0")"
# .env is not shell syntax (values may contain spaces and <>), so read single keys instead of sourcing it.
envval() { [[ -f .env ]] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- || true; }
DIR="${BACKUP_DIR:-$(envval BACKUP_DIR)}"; DIR="${DIR:-./backups}"
KEEP="${BACKUP_KEEP_DAYS:-$(envval BACKUP_KEEP_DAYS)}"; KEEP="${KEEP:-14}"
ts=$(date -u +%Y%m%dT%H%M%SZ)
out="$DIR/$ts"
mkdir -p "$out"
chmod 700 "$DIR"

# Custom-format dump: compressed, and restorable table by table with pg_restore.
docker compose exec -T db pg_dump -U talentpilot -d talentpilot -Fc > "$out/db.dump"
docker compose exec -T db pg_restore --list < "$out/db.dump" > /dev/null   # fails if the dump is unreadable

# The API container mounts the storage volume at /data/storage.
docker compose exec -T api tar -C /data -czf - storage > "$out/storage.tgz"
tar -tzf "$out/storage.tgz" > /dev/null

# InterviewForge (practice area): its own database.
docker compose exec -T forge-db pg_dump -U interviewforge -d interviewforge -Fc > "$out/forge.dump"
docker compose exec -T forge-db pg_restore --list < "$out/forge.dump" > /dev/null

chmod 600 "$out"/*
echo "backup written: $out ($(du -sh "$out" | cut -f1))"

find "$DIR" -mindepth 1 -maxdepth 1 -type d -name '20*Z' -mtime +"$KEEP" -print -exec rm -rf {} +
