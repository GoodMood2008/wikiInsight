#!/usr/bin/env bash
# 容器内启动：日志轮转 + 后端 + 前端 + wait + 清理

set -euo pipefail
cd "$(dirname "$0")"

log_info() { echo "$(date '+%Y-%m-%d %H:%M:%S') [start_docker][INFO] $*"; }
log_warn() { echo "$(date '+%Y-%m-%d %H:%M:%S') [start_docker][WARN] $*"; }
log_error() { echo "$(date '+%Y-%m-%d %H:%M:%S') [start_docker][ERROR] $*"; }

ROOT_DIR="$(pwd)"
BACKEND_PORT="${BACKEND_PORT:-9300}"
FRONTEND_PORT="${FRONTEND_PORT:-3005}"
BACKEND_URL="${BACKEND_URL:-http://127.0.0.1:${BACKEND_PORT}}"

LOG_DIR="${ROOT_DIR}/workspace/logs"
BACKEND_LOG="${LOG_DIR}/wikiinsight_backend_run.log"
BACKEND_PID="${LOG_DIR}/wikiinsight_backend_pid.log"
FRONTEND_LOG="${LOG_DIR}/wikiinsight_frontend_run.log"
FRONTEND_PID="${LOG_DIR}/wikiinsight_frontend_pid.log"
ROTATE_LOG="${LOG_DIR}/rotate_logs_run.log"
ROTATE_PID="${LOG_DIR}/rotate_logs_pid.log"

mkdir -p "${LOG_DIR}"
rm -f "$BACKEND_PID" "$BACKEND_LOG" "$FRONTEND_PID" "$FRONTEND_LOG" "$ROTATE_PID" "$ROTATE_LOG"

if [[ ! -f /app/.langchain_agentx/provider/model_profiles.yaml ]]; then
  log_warn "model_profiles.yaml not found in provider volume (first deploy is OK)"
fi

log_info "ROOT_DIR=${ROOT_DIR}"
log_info "BACKEND_PORT=${BACKEND_PORT}, FRONTEND_PORT=${FRONTEND_PORT}, BACKEND_URL=${BACKEND_URL}"
log_info "Starting log rotation service..."
if [ -f "rotate_logs.sh" ]; then
  chmod +x rotate_logs.sh
  WORKSPACE_DIR="${WORKSPACE_DIR:-/app/workspace}" nohup ./rotate_logs.sh > "$ROTATE_LOG" 2>&1 &
  ROTATE_PID_VALUE=$!
  echo "$ROTATE_PID_VALUE" > "$ROTATE_PID"
  log_info "Log rotation service started with PID=$ROTATE_PID_VALUE, log=$ROTATE_LOG"
else
  log_warn "rotate_logs.sh not found, skipping log rotation service"
  ROTATE_PID_VALUE=""
fi

log_info "Starting backend..."
(
  if pgrep -f "uvicorn back_end.app.main:app" >/dev/null; then
    log_error "Backend is already running."
    exit 1
  fi
  export PYTHONPATH="$ROOT_DIR"
  /root/agent_venv/bin/python -m uvicorn back_end.app.main:app --host 0.0.0.0 --port "${BACKEND_PORT}"
) >>"$BACKEND_LOG" 2>&1 &
BACKEND_PID_VALUE=$!
echo "$BACKEND_PID_VALUE" > "$BACKEND_PID"
log_info "Backend started PID=$BACKEND_PID_VALUE, log=$BACKEND_LOG"

log_info "Waiting backend health..."
BACKEND_READY=0
for i in $(seq 1 60); do
  if curl -sf "${BACKEND_URL}/wikiinsight/health" >/dev/null 2>&1; then
    BACKEND_READY=1
    log_info "Backend health check passed at attempt=$i"
    break
  fi
  if [ $((i % 10)) -eq 0 ]; then
    log_warn "Backend health still not ready, attempt=$i"
  fi
  sleep 1
done
if [ "$BACKEND_READY" -ne 1 ]; then
  log_error "Backend health check timeout after 60 attempts"
  exit 1
fi

log_info "Starting frontend..."
(
  cd "$ROOT_DIR/front_end"

  if [ -f ".env" ]; then
    rm -f .env
  fi
  if [ -n "${SERVER_BASE_URL:-}" ] || [ -n "${NEXT_PUBLIC_SERVER_BASE_URL:-}" ] || [ -n "${IP:-}" ]; then
    [ -n "${SERVER_BASE_URL:-}" ] && echo "SERVER_BASE_URL=${SERVER_BASE_URL}" >> .env
    [ -n "${NEXT_PUBLIC_SERVER_BASE_URL:-}" ] && echo "NEXT_PUBLIC_SERVER_BASE_URL=${NEXT_PUBLIC_SERVER_BASE_URL}" >> .env
    [ -n "${IP:-}" ] && echo "NEXT_PUBLIC_IP=${IP}" >> .env
  fi

  export SERVER_BASE_URL="${SERVER_BASE_URL:-$BACKEND_URL}"
  if pgrep -f "next start" >/dev/null; then
    log_error "Frontend is already running."
    exit 1
  fi
  log_info "Running frontend build..."
  npm run build
  log_info "Starting frontend server..."
  npm run start -- -p "${FRONTEND_PORT}" -H 0.0.0.0 >>"$FRONTEND_LOG" 2>&1
) &
FRONTEND_PID_VALUE=$!
echo "$FRONTEND_PID_VALUE" > "$FRONTEND_PID"
log_info "Frontend started PID=$FRONTEND_PID_VALUE, log=$FRONTEND_LOG"

log_info "Waiting backend PID=$BACKEND_PID_VALUE and frontend PID=$FRONTEND_PID_VALUE to exit..."
wait "$BACKEND_PID_VALUE"
BACKEND_EXIT_CODE=$?
wait "$FRONTEND_PID_VALUE"
FRONTEND_EXIT_CODE=$?
log_info "Process exits: backend=$BACKEND_EXIT_CODE, frontend=$FRONTEND_EXIT_CODE"

if [ -n "${ROTATE_PID_VALUE:-}" ]; then
  log_info "Stopping log rotation service PID=$ROTATE_PID_VALUE..."
  kill "$ROTATE_PID_VALUE" 2>/dev/null || true
  rm -f "$ROTATE_PID"
  log_info "Log rotation service stopped"
fi

if [[ $BACKEND_EXIT_CODE -eq 0 && $FRONTEND_EXIT_CODE -eq 0 ]]; then
  log_info "Both processes exited cleanly."
  exit 0
fi
log_error "One or more processes exited with error."
exit 1
