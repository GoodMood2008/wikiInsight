# WikiInsight - Claude 入口地图

> 本文档是智能体的入口，指向 docs/ 目录下的详细信息源。

---

## 当前范围

本工程已落地定时任务：首页任务卡、凭据入库、窗口下载、逐页编译、日期报告、目录页、进程内调度、用量入口。权限限制已落地：仅 10041713 为管理员，配置与任务写操作仅管理员，普通用户只读。
后续功能仍按文档链开发：架构对照 → 方案 → 实施计划 → 评审 → 编码。

---

## Quick Start

```bash
# 后端启动（必须从项目根目录）
python3 -m back_end.app.main

# 前端启动
cd front_end && npm run dev

# 运行测试
source ~/agent_venv/bin/activate && pytest back_end/app/test_main.py -v

# 前端编译检查
cd front_end && npm run build
```

---

## 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                      WikiInsight                            │
│  ┌─────────────────┐    HTTP    ┌─────────────────────────┐│
│  │ front_end:3005  │ ─────────▶ │ back_end:9300           ││
│  │ Next.js 15      │            │ FastAPI + SQLite        ││
│  └─────────────────┘            └─────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

数据目录：`.wiki_insight/`。接口前缀：`/wikiinsight`。

---

## 文档结构

```
docs/
├── Agent.md
├── architecture/README.md
├── design-docs/README.md
├── references/README.md
├── exec-plan/README.md
├── release/README.md
├── bug/README.md
└── experience/README.md
```

---

## 快速导航

| 主题 | 推荐阅读 |
|------|---------|
| 架构 / 方案 / 计划 / 评审 skill | `.claude/skills/architecture-design` · `design-doc` · `impl-plan` · `doc-review` |
| 定时任务架构 | [docs/architecture/01_定时任务子系统.html](docs/architecture/01_定时任务子系统.html) |
| 定时任务方案 | [docs/design-docs/01_定时任务.html](docs/design-docs/01_定时任务.html)（v0.11 评审通过） |
| 定时任务计划 | [docs/exec-plan/active/定时任务-2026-12-30.html](docs/exec-plan/active/定时任务-2026-12-30.html)（v0.2 已完成） |
| 定时任务发布 | [docs/release/2026-12-30-定时任务.md](docs/release/2026-12-30-定时任务.md) |
| 首页用量入口 | 管理员 footer 图标，面板复用 SDK；方案见定时任务全栈文档 |
| 权限限制 | 登录后仅 10041713 为管理员；方案见 [docs/design-docs/02_权限限制.html](docs/design-docs/02_权限限制.html)；发布见 [docs/release/2026-12-30-权限限制.md](docs/release/2026-12-30-权限限制.md) |
| Workflow 构建经验 | [docs/experience/README.md](docs/experience/README.md) |
| 架构文档编写 | [.claude/skills/architecture-design/references/architecture-authoring-guide.md](.claude/skills/architecture-design/references/architecture-authoring-guide.md) |
| 测试指南 | [.claude/skills/unit-test/references/testing-guide.md](.claude/skills/unit-test/references/testing-guide.md) |
| 故障单索引 | [bug/README.md](docs/bug/README.md) |
| 发布说明索引 | [release/README.md](docs/release/README.md) |

---

## 工作计划规则（强约束）
1. 每个大的新功能必须先建立执行计划文档：放到 `docs/exec-plan/active/` 下。
2. 每天正式开始编码前，先检查并确认当天计划是否有变更、是否缺少关键验收点，然后再动代码。
3. 文档链按 skill 执行：架构对照/编写用 `architecture-design`，方案用 `design-doc`，计划用 `impl-plan`，方案或计划评审用 `doc-review`。
4. 实施计划的最后一个阶段必须含收尾文档：功能改进写 `docs/release/`，故障修复写 `docs/bug/`。

## 编码规范（强约束）
5. **后端必须使用 OOP 风格**：业务逻辑必须封装在类中。测试文件命名严格遵循 `test_<被测文件名>.py`。
6. **文件头部必须有简要说明**：新增/重构模块需在文件头写明职责、链路位置。

---

## 行为准则

编码前先想清楚；先追求简单；外科手术式修改；目标驱动执行，每一步都要有可验证检查点。
