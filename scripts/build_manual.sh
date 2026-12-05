#!/usr/bin/env bash
# Rebuilds the staff manual into build/manual/ (manual.html and manual.pdf).
# Uses a throwaway demo database made by seed_demo; never touches data/.
set -euo pipefail

cd "$(dirname "$0")/.."
OUT="build/manual"
WORK="$(mktemp -d)"
PORT="${MANUAL_PORT:-8791}"
SERVER_PID=""

cleanup() {
  if [ -n "$SERVER_PID" ]; then kill "$SERVER_PID" 2>/dev/null || true; fi
  rm -rf "$WORK"
}
trap cleanup EXIT

export DNB_DB_PATH="$WORK/demo.sqlite3"
export DNB_SECRET_KEY="manual-build-only"
export DNB_DEBUG=1

echo "Making the demo database"
uv run python manage.py migrate --noinput >/dev/null
uv run python manage.py seed_demo >/dev/null

echo "Starting the app on port $PORT"
uv run python manage.py runserver "127.0.0.1:$PORT" --noreload >"$WORK/server.log" 2>&1 &
SERVER_PID=$!
for _ in $(seq 1 60); do
  if curl -s -o /dev/null "http://127.0.0.1:$PORT/accounts/login/"; then break; fi
  sleep 0.5
done

echo "Capturing screenshots"
node scripts/manual_shots.mjs "http://127.0.0.1:$PORT" "$WORK/shots"

echo "Building the manual"
mkdir -p "$OUT"
uv run python manage.py build_manual --shots "$WORK/shots" --out "$OUT/manual.html" --pdf "$OUT/manual.pdf"
echo "Done: $OUT/manual.html and $OUT/manual.pdf"
