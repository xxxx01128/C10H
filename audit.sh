#!/usr/bin/env bash
# Hermes 环境体检：只读检查，不修改任何配置。
# 用法: bash audit.sh [--json] [--fix-hint]
set -u
JSON=0
FIXHINT=0
for a in "$@"; do
  case "$a" in
    --json) JSON=1 ;;
    --fix-hint) FIXHINT=1 ;;
  esac
done

HH="${HERMES_HOME:-$HOME/.hermes}"
FAIL=0
WARN=0
ROWS=()

add() { # level, layer, detail, fix
  local fix="${4:-}"
  ROWS+=("$1|$2|$3|$fix")
  [ "$1" = "FAIL" ] && FAIL=$((FAIL + 1))
  [ "$1" = "WARN" ] && WARN=$((WARN + 1))
}

# 1. 版本
if command -v hermes >/dev/null 2>&1; then
  ver="$(hermes --version 2>/dev/null | head -1)"
  add PASS version "${ver:-hermes 在 PATH 中}" "export PATH=\"\$HOME/.local/bin:\$PATH\""
else
  add FAIL version "hermes 命令不可用" "export PATH=\"\$HOME/.local/bin:\$PATH\"  (或重跑 install.sh)"
fi

# 2. Provider
prov="$(grep -E '^  provider:' "$HH/config.yaml" 2>/dev/null | head -1 | awk -F'"' '{print $2}')"
model="$(grep -E '^  default:' "$HH/config.yaml" 2>/dev/null | head -1 | awk -F'"' '{print $2}')"
url="$(grep -E '^  base_url:' "$HH/config.yaml" 2>/dev/null | head -1 | awk -F'"' '{print $2}')"
if [ -z "$prov" ] || [ "$prov" = "auto" ]; then
  if grep -qE '^[A-Z_]+_API_KEY=sk-|^[A-Z_]+_API_KEY=.' "$HH/.env" 2>/dev/null; then
    add PASS provider "provider=auto，.env 中有 provider key"
  else
    add FAIL provider "provider=auto 且没有任何 provider 凭据" "hermes model  或  hermes config set model.provider custom"
  fi
else
  add PASS provider "provider=$prov model=$model base_url=${url:-默认}"
fi

# 3. 记忆
mem_user="$HH/memories/USER.md"
mem_agent="$HH/memories/MEMORY.md"
if [ -s "$mem_user" ] || [ -s "$mem_agent" ]; then
  u=$(cat "$mem_user" 2>/dev/null | wc -c); m=$(cat "$mem_agent" 2>/dev/null | wc -c)
  add PASS memory "USER.md=${u:-0}B MEMORY.md=${m:-0}B"
else
  add WARN memory "memories/ 为空：还没写过长期记忆（功能正常，只是没数据）" "让 Agent 说一句『记住…』触发 memory 工具"
fi

# 4. 会话库 + FTS5
db="$HH/state.db"
if [ -s "$db" ]; then
  fts="$(python3 - "$db" <<'EOF'
import sqlite3,sys
c=sqlite3.connect(sys.argv[1])
print(c.execute("select count(*) from sqlite_master where name in ('messages_fts','messages_fts_trigram')").fetchone()[0])
EOF
)"
  if [ "${fts:-0}" = "0" ]; then
    add WARN statedb "state.db 存在但 FTS5 索引表缺失" "hermes doctor"
  else
    add PASS statedb "state.db=$(stat -c %s "$db" 2>/dev/null || stat -f %z "$db")B fts_tables=${fts}"
  fi
else
  add FAIL statedb "state.db 不存在或为空" "hermes doctor"
fi

# 5. 定时任务
jobs="$(hermes cron list 2>/dev/null | grep -c 'active' || true)"
if [ -f "$HH/cron/executions.db" ]; then
  add PASS cron "已登记任务=${jobs}，executions.db 在位" "hermes cron list"
else
  add WARN cron "未发现 executions.db（还没执行过任务）" "hermes cron create '0 9 * * *' --name demo --script ..."
fi

# 6. 网关
pidfile="$HH/gateway.pid"
if [ -s "$pidfile" ]; then
  pid="$(python3 -c "import json,sys;print(json.load(open('$pidfile'))['pid'])" 2>/dev/null)"
  if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
    add PASS gateway "gateway 存活 pid=$pid"
  else
    add WARN gateway "gateway.pid 残留但进程已死" "hermes gateway stop && hermes gateway start"
  fi
else
  add WARN gateway "网关未运行（只跑 CLI 时正常）" "hermes gateway run"
fi

# 7. 技能
n_skills="$(find "$HH/skills" -name SKILL.md 2>/dev/null | wc -l)"
add PASS skills "已安装技能=${n_skills}"

if [ "$JSON" -eq 1 ]; then
  total=$(( ${#ROWS[@]} ))
  printf '{"total":%d,"fail":%d,"warn":%d,"checks":[' "$total" "$FAIL" "$WARN"
  i=0
  for r in "${ROWS[@]}"; do
    IFS='|' read -r lv layer detail fix <<<"$r"
    i=$((i + 1))
    [ $i -gt 1 ] && printf ','
    printf '{"level":"%s","layer":"%s","detail":"%s","fix":"%s"}' "$lv" "$layer" "${detail//\"/\'}" "${fix//\"/\'}"
  done
  printf '],"verdict":"%s"}\n' "$([ "$FAIL" -eq 0 ] && { [ "$WARN" -eq 0 ] && echo READY || echo DEGRADED; } || echo BROKEN)"
  exit 0
fi

echo "Hermes 环境体检 · $(date '+%F %T %Z')"
echo "----------------------------------------"
printf '%-5s %-9s %s\n' "级别" "层" "详情"
for r in "${ROWS[@]}"; do
  IFS='|' read -r lv layer detail fix <<<"$r"
  printf '%-5s %-9s %s\n' "$lv" "$layer" "$detail"
  if [ "$FIXHINT" -eq 1 ] && [ "$lv" != "PASS" ]; then
    printf '      └─ 修复: %s\n' "$fix"
  fi
done
echo "----------------------------------------"
if [ "$FAIL" -gt 0 ]; then
  echo "总体结论: BROKEN（$FAIL 项 FAIL，$WARN 项 WARN）"
elif [ "$WARN" -gt 0 ]; then
  echo "总体结论: DEGRADED（0 FAIL，$WARN 项 WARN）"
else
  echo "总体结论: READY"
fi
