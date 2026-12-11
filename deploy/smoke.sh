#!/usr/bin/env bash
# Post-deploy smoke test against the public URL (through Caddy, exactly as a browser sees it).
#   deploy/smoke.sh https://app.example.com
# Optional: SMOKE_EMAIL / SMOKE_PASSWORD (a super admin) also checks sign-in, the admin API and the worker heartbeat.
set -euo pipefail
BASE="${1:?usage: smoke.sh <base url>}"
BASE="${BASE%/}"
CURL=(curl -sS --max-time 15 --retry 3 --retry-delay 2 --retry-all-errors)
fail() { echo "SMOKE FAIL: $*" >&2; exit 1; }
pass() { echo "ok  $*"; }

health=$("${CURL[@]}" "$BASE/api/health") || fail "/api/health unreachable"
for k in api database redis; do
  grep -q "\"$k\":\"ok\"" <<<"$health" || fail "/api/health: $k not ok ($health)"
done
pass "API, database and Redis healthy"

page=$(mktemp); trap 'rm -f "$page"' EXIT
code=$("${CURL[@]}" -o "$page" -w '%{http_code}' "$BASE/login")
[[ "$code" == 200 ]] || fail "/login returned $code"
grep -qi "TalentPilot" "$page" || fail "/login does not look like the TalentPilot app"
pass "web app serves /login"

# The realtime channel must upgrade on the same origin (/api/ws through the proxy).
ws=$(curl -sS --http1.1 -i -N --max-time 3 -o - \
  -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" "$BASE/api/ws" 2>/dev/null | head -1 || true)
grep -q " 101" <<<"$ws" || fail "websocket upgrade on /api/ws failed (${ws:-no response})"
pass "websocket upgrades on /api/ws"

# InterviewForge (practice area) behind /forge: API healthy and the web app built for the /forge/ base path.
fh=$("${CURL[@]}" "$BASE/forge/api/health") || fail "/forge/api/health unreachable"
grep -q '"db":true' <<<"$fh" || fail "/forge/api/health: database not ok ($fh)"
"${CURL[@]}" -L "$BASE/forge/" | grep -q '/forge/assets/' || fail "/forge/ is not serving the /forge-built web app"
pass "practice area (InterviewForge) healthy at /forge"

if [[ -n "${SMOKE_EMAIL:-}" && -n "${SMOKE_PASSWORD:-}" ]]; then
  body=$(python3 -c 'import json, os; print(json.dumps({"email": os.environ["SMOKE_EMAIL"], "password": os.environ["SMOKE_PASSWORD"]}))')
  token=$("${CURL[@]}" -H 'Content-Type: application/json' -d "$body" "$BASE/api/auth/login" \
    | python3 -c 'import json, sys; print(json.load(sys.stdin).get("access_token", ""))') || true
  [[ -n "$token" ]] || fail "sign-in as SMOKE_EMAIL failed"
  pass "sign-in works"
  # The worker starts after the API, so give its first heartbeat up to a minute.
  for _ in $(seq 1 12); do
    admin=$("${CURL[@]}" -H "Authorization: Bearer $token" "$BASE/api/admin/health") || fail "/api/admin/health failed"
    worker=$(python3 -c 'import json, sys; print(json.load(sys.stdin).get("worker"))' <<<"$admin")
    [[ "$worker" == ok ]] && break
    sleep 5
  done
  [[ "$worker" == ok ]] || fail "worker heartbeat missing (worker: $worker)"
  pass "worker heartbeat present"
fi
echo "smoke test passed: $BASE"
