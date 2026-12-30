---
name: quality-check
description: WikiInsight 质量检查：核对当前 MVP 的端口、路由前缀、数据目录、Docker 配置，以及源码中是否残留已删除能力。修改后端路由、前端代理、启动脚本、Dockerfile 或 docker-compose 时使用。
---

# Quality Check — WikiInsight

检查当前工程是否仍符合 MVP 边界：FastAPI `:9300`、Next.js `:3005`、前缀 `/wikiinsight`、数据目录 `.wiki_insight/`。

## 何时调用

- 修改 `back_end/app/main.py`、路由、`front_end/next.config.ts`
- 修改 `Dockerfile`、`docker-compose.yml`、`.dockerignore`、`start_docker.sh`
- 怀疑源码或脚本仍指向已删除能力

## 何时不调用

- 纯文案、与运行边界无关的样式改动
- 只改 `docs/` 或开发 skill 正文

## 快速执行

```bash
python3 .claude/skills/quality-check/scripts/check.py
python3 .claude/skills/quality-check/scripts/check.py --verbose
python3 .claude/skills/quality-check/scripts/check.py --json
```

退出码：0 = 全通过，1 = 有问题。

## 检查项

1. 后端入口端口 `9300`、健康检查 `/wikiinsight/health`
2. 前端开发端口 `3005`，代理 `/wikiinsight` 与 `/api/auth`、`/api/llm-config`
3. 数据目录 `.wiki_insight`，不挂载原工程数据目录
4. Docker 镜像名 `wikiinsight:V1.0`，容器端口 9300 / 3005
5. 制品库密钥只通过构建参数传入
6. 源码与运行脚本中不出现已删除业务目录或旧前缀

已知陷阱见 `KNOWN_TRAPS.md`。
