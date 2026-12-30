#!/usr/bin/env bash
# 日志轮转 + workspace 清理服务
# - 应用日志按大小轮转（application.log）
# - 运行日志按大小轮转（start_docker.sh 产生的 *_run.log 等）
# - workspace 其他目录（排除 logs）按保留天数清理文件、清理空目录
# - 输出 workspace 磁盘占用
#
# 作为后台服务运行（由 start_docker.sh nohup 拉起）。

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
log_info() { echo "$(date '+%Y-%m-%d %H:%M:%S') [rotate_logs][INFO] $*"; }
log_warn() { echo "$(date '+%Y-%m-%d %H:%M:%S') [rotate_logs][WARN] $*"; }

# 默认优先容器内目录；若在宿主机单独运行则退化到本仓库 workspace
if [ -z "${WORKSPACE_DIR:-}" ]; then
  if [ -d "/app/workspace" ]; then
    WORKSPACE_DIR="/app/workspace"
  else
    WORKSPACE_DIR="${SCRIPT_DIR}/workspace"
  fi
fi
LOG_DIR="${LOG_DIR:-$WORKSPACE_DIR/logs}"

# 清理策略
FILE_RETENTION_DAYS="${FILE_RETENTION_DAYS:-7}"   # workspace 其他目录文件保留天数
CHECK_INTERVAL="${CHECK_INTERVAL:-3600}"          # 1 小时检查一次

# 轮转阈值/保留（可通过环境变量覆盖）
APP_MAX_SIZE_MB="${APP_MAX_SIZE_MB:-50}"
APP_MAX_FILES="${APP_MAX_FILES:-10}"
RUN_MAX_SIZE_MB="${RUN_MAX_SIZE_MB:-100}"
RUN_MAX_FILES="${RUN_MAX_FILES:-5}"

mkdir -p "$LOG_DIR"

get_cleanup_dirs() {
  local cleanup_dirs=()
  if [ -d "$WORKSPACE_DIR" ]; then
    for dir in "$WORKSPACE_DIR"/*; do
      if [ -d "$dir" ]; then
        local dir_name
        dir_name="$(basename "$dir")"
        if [ "$dir_name" != "logs" ]; then
          cleanup_dirs+=("$dir")
        fi
      fi
    done
  fi
  printf '%s\n' "${cleanup_dirs[@]}"
}

rotate_by_size() {
  local log_file="$1"
  local max_size_mb="$2"
  local max_files="$3"

  [ -f "$log_file" ] || return 0

  local file_size_mb
  file_size_mb=$(( $(stat -c%s "$log_file") / 1024 / 1024 ))

  if [ "$file_size_mb" -le "$max_size_mb" ]; then
    return 0
  fi

  echo "$(date): Rotating $log_file (${file_size_mb}MB > ${max_size_mb}MB)"

  # ${log_file}.(max_files-1) -> .max_files
  local i
  for i in $(seq $((max_files - 1)) -1 1); do
    if [ -f "${log_file}.${i}" ]; then
      mv "${log_file}.${i}" "${log_file}.$((i + 1))"
    fi
    if [ -f "${log_file}.${i}.gz" ]; then
      mv "${log_file}.${i}.gz" "${log_file}.$((i + 1)).gz"
    fi
  done

  mv "$log_file" "${log_file}.1"
  : > "$log_file"

  # 压缩旧日志（从 2 开始，避免刚轮转的 .1 影响排查）
  for i in $(seq 2 "$max_files"); do
    if [ -f "${log_file}.${i}" ] && [ ! -f "${log_file}.${i}.gz" ]; then
      gzip -f "${log_file}.${i}"
    fi
  done
}

rotate_app_logs() {
  # 后端默认日志（见 back_end/tools/logging_config.py）
  rotate_by_size "$LOG_DIR/application.log" "$APP_MAX_SIZE_MB" "$APP_MAX_FILES"
}

rotate_run_logs() {
  # 运行日志（中优先级）：backend_run / frontend_run 特殊处理
  # 本工程不强依赖固定文件名：统一按 *_run.log 模式轮转，避免改名后漏轮转
  local f
  shopt -s nullglob
  for f in "$LOG_DIR"/*_run.log; do
    rotate_by_size "$f" "$RUN_MAX_SIZE_MB" "$RUN_MAX_FILES"
  done
  shopt -u nullglob
}

cleanup_other_directories() {
  local retention_days="$1"
  local current_time
  current_time=$(date +%s)
  local max_age_seconds=$((retention_days * 24 * 3600))
  local total_cleaned=0

  echo "$(date): Cleaning files older than ${retention_days} days (excluding logs)..."

  local cleanup_dirs
  mapfile -t cleanup_dirs < <(get_cleanup_dirs)

  local dir
  for dir in "${cleanup_dirs[@]}"; do
    [ -d "$dir" ] || continue
    local dir_cleaned=0

    local file
    for file in "$dir"/*; do
      if [ -f "$file" ]; then
        local file_time
        file_time=$(stat -c%Y "$file")
        local age_seconds=$((current_time - file_time))
        if [ "$age_seconds" -gt "$max_age_seconds" ]; then
          rm -f "$file"
          ((dir_cleaned++)) || true
          ((total_cleaned++)) || true
        fi
      fi
    done

    if [ "$dir_cleaned" -gt 0 ]; then
      echo "  Cleaned $dir_cleaned files from $dir"
    fi
  done

  echo "$(date): Total expired files cleaned: $total_cleaned"
}

cleanup_empty_directories() {
  echo "$(date): Cleaning empty directories (excluding logs)..."
  local total_cleaned=0

  local cleanup_dirs
  mapfile -t cleanup_dirs < <(get_cleanup_dirs)

  local dir
  for dir in "${cleanup_dirs[@]}"; do
    if [ -d "$dir" ] && [ -z "$(ls -A "$dir" 2>/dev/null || true)" ]; then
      rmdir "$dir" 2>/dev/null || true
      ((total_cleaned++)) || true
    fi
  done

  echo "$(date): Total empty directories cleaned: $total_cleaned"
}

show_disk_usage() {
  echo "$(date): Current disk usage under $WORKSPACE_DIR:"
  du -sh "$WORKSPACE_DIR"/* 2>/dev/null | sort -hr || true
  echo "$(date): Total workspace size:"
  du -sh "$WORKSPACE_DIR" 2>/dev/null || true
}

log_info "Starting log rotation and workspace cleanup service..."
log_info "SCRIPT_DIR=$SCRIPT_DIR"
log_info "WORKSPACE_DIR=$WORKSPACE_DIR"
log_info "LOG_DIR=$LOG_DIR"
log_info "Retention days (non-logs)=${FILE_RETENTION_DAYS}"
log_info "Check interval=${CHECK_INTERVAL}s"
log_info "App rotate policy: ${APP_MAX_SIZE_MB}MB/${APP_MAX_FILES} files"
log_info "Run rotate policy: ${RUN_MAX_SIZE_MB}MB/${RUN_MAX_FILES} files"

# 首次清理/输出
cleanup_other_directories "$FILE_RETENTION_DAYS"
cleanup_empty_directories
show_disk_usage

while true; do
  log_info "Rotation tick start"
  rotate_app_logs

  # 每 4 小时检查一次 run 日志轮转
  if [ $(( $(date +%H) % 4 )) -eq 0 ]; then
    log_info "Run-log rotation window hit"
    rotate_run_logs
  fi

  # 每天凌晨 2 点清理 workspace 其他目录
  current_hour="$(date +%H)"
  if [ "$current_hour" = "02" ]; then
    log_info "Daily cleanup window hit (02:xx)"
    cleanup_other_directories "$FILE_RETENTION_DAYS"
    cleanup_empty_directories
    show_disk_usage
  fi

  log_info "Rotation tick end, sleep ${CHECK_INTERVAL}s"
  sleep "$CHECK_INTERVAL"
done

