# WikiInsight 文档系统

> 本文档是智能体的入口地图，指向各子目录下的详细信息源。

## 文档结构

```
docs/
├── architecture/README.md
├── design-docs/README.md
├── references/README.md
├── exec-plan/README.md
├── release/README.md
├── bug/README.md
└── experience/README.md
```

## 核心原则

1. 后端从项目根目录运行
2. 前端使用 CSS Modules 与现有卡片风格
3. 数据落在 `.wiki_insight/`
4. 接口前缀 `/wikiinsight`
5. 后续功能按文档链向上开发，骨架阶段不预埋未实现的业务模块

## 当前 MVP

| 已有 | 尚未开发 |
|------|----------|
| 首页外壳、使用手册、登录、模型配置、管理员 | 后续业务功能，按文档链开发 |

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI + SQLite |
| 前端 | Next.js 15 + TypeScript |
