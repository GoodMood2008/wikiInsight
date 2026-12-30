#!/usr/bin/env bash
# WikiInsight Docker 镜像构建脚本
# 只负责构建镜像，不启动容器

set -euo pipefail
cd "$(dirname "$0")"

VERSION="V1.0"
IMAGE_NAME="wikiinsight"
FULL_IMAGE_NAME="${IMAGE_NAME}:${VERSION}"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

DOCKER_BIN="docker"
if ! docker info >/dev/null 2>&1; then
  if command -v sudo >/dev/null 2>&1 && sudo -n docker info >/dev/null 2>&1; then
    DOCKER_BIN="sudo docker"
  fi
fi

search_text() {
  if command -v rg >/dev/null 2>&1; then
    rg "$@"
  elif [ -x "./rg" ]; then
    ./rg "$@"
  else
    grep -E "$@"
  fi
}

show_help() {
  cat <<EOF
WikiInsight Docker 镜像构建脚本

用法: $0 [--cache|--cleanup-old|--help]

参数:
  --cache      使用构建缓存（默认不使用缓存）
  --cleanup-old  构建前清理同名旧镜像（交互确认）
  --help       显示帮助

说明:
  - 镜像名称固定为: ${FULL_IMAGE_NAME}
  - 版本号固定为 V1.0，不进行自动升级或漂移
  - 制品库密钥通过环境变量 ARTIFACTORY_API_KEY 传入，不写入仓库
EOF
}

check_prerequisites() {
  print_info "检查构建前置条件..."

  if ! command -v docker >/dev/null 2>&1; then
    print_error "未检测到 docker 命令，请先安装 Docker"
    exit 1
  fi

  if ! ${DOCKER_BIN} info >/dev/null 2>&1; then
    print_error "当前用户无 Docker 权限，且 sudo 免密不可用"
    print_warning "可选修复："
    print_warning "1) 使用 sudo 执行: sudo ./make_docker.sh"
    print_warning "2) 或将用户加入 docker 组: sudo usermod -aG docker \$USER && newgrp docker"
    exit 1
  fi

  if [ ! -f "Dockerfile" ]; then
    print_error "当前目录缺少 Dockerfile"
    exit 1
  fi

  if [ ! -f "rg" ]; then
    print_error "当前目录缺少 rg 二进制，镜像构建需要它"
    exit 1
  fi

  if [ ! -f "pip.conf" ]; then
    print_error "当前目录缺少 pip.conf"
    exit 1
  fi

  if [ ! -f "docker-compose.yml" ]; then
    print_warning "当前目录缺少 docker-compose.yml（构建本身不阻塞）"
  fi

  print_success "前置条件检查通过"
}

show_build_info() {
  print_info "=== Docker 镜像构建信息 ==="
  echo "  镜像名称: ${FULL_IMAGE_NAME}"
  echo "  构建目录: $(pwd)"
  echo "  Dockerfile: $(ls -la Dockerfile | awk '{print $5}') bytes"
  echo "  构建时间: $(date '+%Y-%m-%d %H:%M:%S')"
  echo "  构建用户: $(whoami)"
  echo "================================"
}

cleanup_old_images() {
  print_info "检查是否存在同名旧镜像..."
  if ${DOCKER_BIN} images | search_text -q "^${IMAGE_NAME}[[:space:]]"; then
    print_warning "发现同名镜像："
    ${DOCKER_BIN} images | search_text "^${IMAGE_NAME}[[:space:]]" || true
    read -r -p "是否删除上述旧镜像? [y/N] " reply
    if [[ "${reply}" =~ ^[Yy]$ ]]; then
      print_info "正在删除旧镜像..."
      ${DOCKER_BIN} images --format "{{.Repository}} {{.ID}}" \
        | search_text "^${IMAGE_NAME}[[:space:]]" \
        | awk '{print $2}' \
        | xargs -r ${DOCKER_BIN} rmi >/dev/null 2>&1 || true
      print_success "旧镜像已清理"
    else
      print_info "跳过旧镜像清理"
    fi
  else
    print_info "未发现同名旧镜像"
  fi
}

build_image() {
  local use_cache="$1"
  local no_cache_flag="--no-cache"
  if [ "$use_cache" = "true" ]; then
    no_cache_flag=""
  fi

  print_info "开始构建镜像: ${FULL_IMAGE_NAME}"
  if [ -n "$no_cache_flag" ]; then
    print_info "构建参数: ${no_cache_flag}"
  else
    print_info "构建参数: 使用缓存"
  fi
  print_info "构建过程可能需要几分钟，请耐心等待..."

  local build_args=()
  if [ -n "${ARTIFACTORY_API_KEY:-}" ]; then
    build_args+=(--build-arg "ARTIFACTORY_API_KEY=${ARTIFACTORY_API_KEY}")
  fi

  if ${DOCKER_BIN} build ${no_cache_flag} "${build_args[@]}" -t "${FULL_IMAGE_NAME}" .; then
    print_success "Docker 镜像构建成功"
  else
    print_error "Docker 镜像构建失败"
    exit 1
  fi
}

show_build_result() {
  print_info "=== 构建结果 ==="
  ${DOCKER_BIN} images | head -1
  ${DOCKER_BIN} images | search_text "^${IMAGE_NAME}[[:space:]]" || true
  IMAGE_SIZE="$(${DOCKER_BIN} images --format "{{.Repository}} {{.Tag}} {{.Size}}" | search_text "^${IMAGE_NAME}[[:space:]]+${VERSION}[[:space:]]" | awk '{print $3}' | head -1)"
  if [ -n "${IMAGE_SIZE:-}" ]; then
    print_info "镜像大小: ${IMAGE_SIZE}"
  fi
  echo
  print_info "使用说明:"
  echo "  1) 构建后启动: ./start_docker_composer.sh"
  echo "  2) 查看镜像: ${DOCKER_BIN} images | grep ${IMAGE_NAME}"
  echo "  3) 查看容器: ${DOCKER_BIN} ps -a | grep wikiinsight || true"
  print_success "构建完成: ${FULL_IMAGE_NAME}"
}

main() {
  local use_cache="false"
  local do_cleanup_old="false"

  for arg in "$@"; do
    case "$arg" in
      -h|--help)
        show_help
        exit 0
        ;;
      --cache)
        use_cache="true"
        ;;
      --cleanup-old)
        do_cleanup_old="true"
        ;;
      *)
        print_error "未知参数: $arg"
        show_help
        exit 1
        ;;
    esac
  done

  print_info "=== WikiInsight Docker 构建开始 ==="
  print_info "固定版本: ${VERSION}"
  print_info "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
  echo

  check_prerequisites
  show_build_info
  if [ "$do_cleanup_old" = "true" ]; then
    cleanup_old_images
  fi
  build_image "$use_cache"
  show_build_result

  print_success "=== 构建流程完成 ==="
}

main "$@"
