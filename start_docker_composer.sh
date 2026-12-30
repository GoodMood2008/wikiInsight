#!/bin/bash

set -e

check_port_free() {
  local PORT="$1"
  if ss -ltn | awk '{print $4}' | grep -E ":${PORT}$" >/dev/null 2>&1; then
    echo "端口 ${PORT} 已被占用，请释放后再运行。"
    echo "   可用命令参考：sudo lsof -iTCP:${PORT} -sTCP:LISTEN -n -P || sudo ss -ltnp | grep :${PORT}"
    exit 1
  fi
}

echo "检查宿主机端口占用情况..."
check_port_free 9300
check_port_free 3005
echo "端口可用：9300, 3005"

DATA_ROOT="${HOME}/.wiki_insight"
echo "正在初始化目录..."
mkdir -p "${DATA_ROOT}"
mkdir -p "${DATA_ROOT}/workspace"
mkdir -p "${HOME}/.langchain_agentx/data"
mkdir -p "${HOME}/.langchain_agentx/provider"
mkdir -p "${HOME}/.langchain_agentx/projects"

echo "确保目录已存在:"
echo " - ${DATA_ROOT}"
echo " - ${DATA_ROOT}/workspace"
echo " - ${HOME}/.langchain_agentx/{data,provider,projects}"

COMPOSE_BIN="docker-compose"
if ! command -v docker-compose >/dev/null 2>&1; then
  if docker compose version >/dev/null 2>&1; then
    COMPOSE_BIN="docker compose"
  fi
fi

echo "启动 Docker Compose 服务中..."
${COMPOSE_BIN} up -d

echo "当前容器状态:"
${COMPOSE_BIN} ps -a

FAILED_CONTAINERS=$(${COMPOSE_BIN} ps --services --filter "status=exited" || true)

if [ -n "$FAILED_CONTAINERS" ]; then
  echo "以下容器未成功运行:"
  echo "$FAILED_CONTAINERS"
  echo "请检查日志：${COMPOSE_BIN} logs <服务名>"
  exit 1
else
  echo "所有容器运行正常，已在后台运行。"
fi
