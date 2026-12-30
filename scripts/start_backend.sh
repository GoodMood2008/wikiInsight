#!/usr/bin/env bash
# 本机启动后端（非 Docker），端口 9300
# 依赖：Python 3.11+，虚拟环境 ~/agent_venv 已创建并安装 back_end/requirements.txt

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

export PYTHONPATH="$ROOT"

VENV_DIR="$HOME/agent_venv"
VENV_PYTHON="$VENV_DIR/bin/python"
VENV_PIP="$VENV_DIR/bin/pip"

if [ ! -x "$VENV_PYTHON" ]; then
  echo "[start_backend] Virtualenv not found at $VENV_DIR, creating..."
  python -m venv "$VENV_DIR"
fi

if [ "${SKIP_PIP:-0}" != "1" ]; then
  echo "[start_backend] Installing/updating backend dependencies in $VENV_DIR ..."
  "$VENV_PIP" install -q -r back_end/requirements.txt
fi

echo "[start_backend] Using venv: $VENV_DIR"
echo "[start_backend] Starting uvicorn on http://0.0.0.0:9300"
exec "$VENV_PYTHON" -m uvicorn back_end.app.main:app --host 0.0.0.0 --port 9300
