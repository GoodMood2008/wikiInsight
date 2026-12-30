#!/usr/bin/env bash
# 本机启动前端开发服务，端口 3005

set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/front_end"

if [ ! -d "node_modules" ]; then
  echo "[start_frontend] Installing dependencies..."
  npm install --legacy-peer-deps
fi

echo "[start_frontend] Starting dev server on http://localhost:3005"
exec npm run dev
