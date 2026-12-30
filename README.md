# WikiInsight

最简 MVP 框架：首页外壳、登录与模型配置、使用手册。后续功能按文档体系开发。

## 本机启动

```bash
# 后端 :9300
./scripts/start_backend.sh

# 前端 :3005
./scripts/start_frontend.sh
```

健康检查：`http://127.0.0.1:9300/wikiinsight/health`

## 容器

```bash
# 如需内网制品库，先导出密钥（不要写入仓库）
# export ARTIFACTORY_API_KEY=...
./make_docker.sh
./start_docker_composer.sh
```

数据目录：宿主机 `$HOME/.wiki_insight`，容器内 `/app/.wiki_insight`。

## 文档

入口见根目录 `CLAUDE.md`。后续功能先写 `docs/` 方案与实施计划，再编码。
