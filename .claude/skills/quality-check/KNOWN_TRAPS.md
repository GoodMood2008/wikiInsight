# 已知陷阱

## 1. 旧前缀残留

- **症状**：前端 404，或请求打到不存在的旧路径
- **防范**：后端业务前缀用 `/wikiinsight`；前端 `rewrites()` 同步该前缀和 `/api/auth`、`/api/llm-config`

## 2. 端口写回原工程

- **症状**：本机或容器起在 9100 / 3002
- **防范**：后端 9300，前端 3005；`package.json`、`start_docker.sh`、`docker-compose.yml` 保持一致

## 3. 数据目录串仓

- **症状**：运行数据写进原工程目录
- **防范**：持久化只落 `.wiki_insight/`；compose 只挂 `$HOME/.wiki_insight`

## 4. 制品库密钥写进仓库

- **症状**：Dockerfile 出现密钥默认值
- **防范**：只保留 `ARG ARTIFACTORY_API_KEY=""`，构建时由环境变量传入
