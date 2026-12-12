#!/usr/bin/env bash
# Local development runner for the TalentPilot backend (API + worker) without Docker for the app processes.
# Postgres and Redis come from docker compose (`docker compose up -d db redis`).
#   scripts/dev.sh start|stop|restart|status|logs [api|worker|forge]
# If interviewforge/ is present and backend/.env sets FORGE_SSO_SECRET, it also runs InterviewForge (the interview
# practice area) on :4600, built for the /forge path that Next.js proxies, with single sign-on from TalentPilot.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BACK="$ROOT/backend"
RUN="$BACK/.run"
mkdir -p "$RUN"
API_PORT="${API_PORT:-8491}"
FORGE="$ROOT/interviewforge"
FORGE_PORT="${FORGE_PORT:-4600}"
WEB_ORIGIN="${WEB_ORIGIN:-http://localhost:3491}"

# Must succeed when backend/.env is absent (e.g. CI): under `set -e` a failing $(forge_secret) aborts the script.
forge_secret() { [[ -f "$BACK/.env" ]] || return 0; sed -n 's/^FORGE_SSO_SECRET=//p' "$BACK/.env" | tail -1; }

start_forge() {
  [[ -d "$FORGE/server" ]] || return 0
  local secret; secret=$(forge_secret)
  [[ -n "$secret" ]] || { echo "forge: skipped (set FORGE_SSO_SECRET in backend/.env to run InterviewForge under /forge)"; return 0; }
  # Rebuild the web app for /forge/ when its sources are newer than the build (or the build is for another base).
  if [[ ! -f "$FORGE/web/dist/index.html" ]] || ! grep -q '/forge/assets/' "$FORGE/web/dist/index.html" \
     || [[ -n "$(find "$FORGE/web/src" "$FORGE/web/vite.config.ts" -newer "$FORGE/web/dist/index.html" -print -quit)" ]]; then
    echo "forge: building web app for /forge/"
    (cd "$FORGE/web" && VITE_BASE=/forge/ npx vite build >"$RUN/forge-build.log" 2>&1) || { echo "forge: build failed, see $RUN/forge-build.log"; return 1; }
  fi
  if [[ -f "$RUN/forge.pid" ]] && kill -0 "$(cat "$RUN/forge.pid")" 2>/dev/null; then echo "forge already running"; return; fi
  cd "$FORGE/server"
  PORT="$FORGE_PORT" APP_ORIGIN="$WEB_ORIGIN/forge" COOKIE_PATH=/forge TALENTPILOT_SSO_SECRET="$secret" \
    nohup ./node_modules/.bin/tsx src/index.ts </dev/null >"$RUN/forge.log" 2>&1 &
  echo $! >"$RUN/forge.pid"
  cd - >/dev/null
  for _ in $(seq 1 30); do curl -sf "http://127.0.0.1:$FORGE_PORT/api/health" >/dev/null && break; sleep 1; done
  echo "forge started (pid $(cat "$RUN/forge.pid"), log $RUN/forge.log): $(curl -s "http://127.0.0.1:$FORGE_PORT/api/health")"
}

start_one() {
  local name=$1; shift
  if [[ -f "$RUN/$name.pid" ]] && kill -0 "$(cat "$RUN/$name.pid")" 2>/dev/null; then
    echo "$name already running (pid $(cat "$RUN/$name.pid"))"; return
  fi
  cd "$BACK"
  nohup "$@" </dev/null >"$RUN/$name.log" 2>&1 &
  echo $! >"$RUN/$name.pid"
  cd - >/dev/null
  echo "$name started (pid $(cat "$RUN/$name.pid"), log $RUN/$name.log)"
}

stop_one() {
  local name=$1
  [[ -f "$RUN/$name.pid" ]] || { echo "$name not running"; return; }
  local pid; pid=$(cat "$RUN/$name.pid")
  if kill -0 "$pid" 2>/dev/null; then
    kill -TERM "$pid"
    # The worker finishes in-flight workflows before exiting (graceful shutdown); give it time.
    for _ in $(seq 1 120); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    kill -0 "$pid" 2>/dev/null && { echo "$name did not stop in time; sending SIGKILL"; kill -KILL "$pid"; }
  fi
  rm -f "$RUN/$name.pid"; echo "$name stopped"
}

start() {
  (cd "$BACK" && .venv/bin/alembic upgrade head)
  start_one api .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT"
  start_one worker .venv/bin/python -m app.worker
  for _ in $(seq 1 30); do curl -sf "http://127.0.0.1:$API_PORT/api/health" >/dev/null && break; sleep 1; done
  curl -s "http://127.0.0.1:$API_PORT/api/health"; echo
  start_forge
}

case "${1:-}" in
  start) start ;;
  stop) stop_one api; stop_one worker; stop_one forge ;;
  restart) stop_one api; stop_one worker; stop_one forge; start ;;
  status) for n in api worker forge; do
            if [[ -f "$RUN/$n.pid" ]] && kill -0 "$(cat "$RUN/$n.pid")" 2>/dev/null; then echo "$n: running (pid $(cat "$RUN/$n.pid"))"; else echo "$n: stopped"; fi
          done ;;
  logs) tail -n 100 -f "$RUN/${2:-api}.log" ;;
  *) echo "usage: $0 start|stop|restart|status|logs [api|worker|forge]"; exit 1 ;;
esac
