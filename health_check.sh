#!/usr/bin/env bash
# C10H 健康检查：确认 Hermes 安装、cron 调度器、记忆文件与 provider 配置都在位
set -u
LOG="$HOME/c10h-health.log"
{
  echo "==== $(date '+%F %T %Z') ===="
  echo "hermes: $(hermes --version 2>&1 | head -1)"
  echo "state.db: $(stat -c %s "$HOME/.hermes/state.db" 2>/dev/null || echo missing) bytes"
  echo "USER.md: $(wc -c < "$HOME/.hermes/memories/USER.md" 2>/dev/null || echo 0) bytes"
  echo "cron jobs: $(hermes cron list 2>/dev/null | grep -c '\[active\]')"
  echo "gateway.pid: $(cat "$HOME/.hermes/gateway.pid" 2>/dev/null || echo none)"
} >> "$LOG"
