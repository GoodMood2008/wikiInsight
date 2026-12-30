#!/bin/bash

set -e

echo "正在关闭并移除 Docker Compose 容器..."

COMPOSE_BIN="docker-compose"
if ! command -v docker-compose >/dev/null 2>&1; then
  if docker compose version >/dev/null 2>&1; then
    COMPOSE_BIN="docker compose"
  fi
fi

${COMPOSE_BIN} down

echo "所有服务已成功停止并清理。"
