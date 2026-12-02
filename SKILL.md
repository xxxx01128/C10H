---
name: hermes-env-audit
description: "体检 Hermes Agent 安装：版本、provider 连通性、记忆落盘、cron 调度、网关进程、技能数量，一次输出可粘贴的体检报告；发现缺项时给出修复命令。"
version: 1.0.0
author: 刘衡慧
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [hermes, ops, diagnosis, 环境体检]
prerequisites:
  commands: [bash, hermes]
---

# Hermes 环境体检

新装一台机器、或者 `hermes` 突然不好用时，先跑一次体检，别急着重装。
本技能把散在 `hermes status` / `hermes doctor` / `hermes cron` 里的信号收成一个
结论明确的报告：哪一层坏了、坏在哪、用哪条命令修。

## 何时使用

- 刚在 Linux / macOS / WSL2 上装完 Hermes，要确认"真的能用"而不是"装完就完事"
- Agent 能对话但记不住东西（记忆没落盘）
- 定时任务建了却不触发（cron 调度器没起）
- 换机器迁移配置后 gateway 起不来

## 用法

```bash
bash scripts/audit.sh              # 人类可读报告
bash scripts/audit.sh --json       # 机器可读，便于贴到 issue / 群聊
bash scripts/audit.sh --fix-hint   # 每项异常后面直接跟修复命令
```

脚本只读不写：不修改 config.yaml、不创建任务、不重启网关。所有"修"的动作都由
人（或 Agent）看完报告后决定，避免体检本身把环境改坏。

## 六层检查项

| 层 | 检查方法 | 常见故障 | 修复入口 |
|---|---|---|---|
| 版本 | `hermes --version` | 命令不在 PATH | `export PATH="$HOME/.local/bin:$PATH"` |
| Provider | 读 `config.yaml` 的 `model.provider/base_url` | `auto` 但没有任何 key | `hermes model` 选 provider |
| 记忆 | `~/.hermes/memories/USER.md`、`MEMORY.md` 是否存在 | 目录为空 = 还没写过记忆 | 正常，让 Agent 用 memory 工具写一次 |
| 会话库 | `~/.hermes/state.db` 大小 + FTS5 表 | state.db 0 字节 | `hermes doctor` |
| 定时任务 | `hermes cron list` 计数 + 调度器进程 | 建了任务但没有 scheduler | `hermes cron status` |
| 网关 | `~/.hermes/gateway.pid` + 进程存活 | pid 文件残留 | `hermes gateway stop && hermes gateway start` |

## 判定口径

- **PASS**：该项存在且可用
- **WARN**：存在但可疑（例如 state.db 有 FTS 表缺失、pid 文件指向已死进程）
- **FAIL**：缺失，直接导致某个功能不可用

报告最后一行给总体结论：`READY` / `DEGRADED` / `BROKEN`，三级分别对应
全部 PASS、有 WARN 无 FAIL、任一 FAIL。

## 注意

- 免费 provider（例如无 key 的公共端点）容易触发 413/402：这是上游额度问题，
  不是安装问题，体检会单独标注，不要按"环境坏了"去重装。
- 体检不检查业务数据（那是 `hermes doctor` 的活），只看"这条链路能不能跑"。
