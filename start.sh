#!/usr/bin/env bash
# 本机一键启动：先后端，再前端

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

START_FRONTEND="${START_FRONTEND:-1}"

cleanup() {
  if [ -n "${BACKEND_PID:-}" ]; then
    kill "$BACKEND_PID" 2>/dev/null || true
  fi
  if [ -n "${FRONTEND_PID:-}" ]; then
    kill "$FRONTEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "[start] Starting backend on :9300 ..."
"$ROOT/scripts/start_backend.sh" &
BACKEND_PID=$!

for i in $(seq 1 30); do
  if curl -sf http://127.0.0.1:9300/wikiinsight/health >/dev/null 2>&1; then
    echo "[start] Backend ready."
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "[start] Backend health check failed."
    exit 1
  fi
  sleep 0.5
done

if [ "$START_FRONTEND" = "1" ]; then
  echo "[start] Starting frontend on :3005 ..."
  "$ROOT/scripts/start_frontend.sh" &
  FRONTEND_PID=$!
  wait "$FRONTEND_PID"
else
  echo "[start] Backend only. Frontend: cd front_end && npm run dev"
  wait "$BACKEND_PID"
fi
