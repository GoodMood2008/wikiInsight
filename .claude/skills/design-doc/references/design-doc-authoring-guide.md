# 技术设计方案编写指南（单 HTML 双流版，WikiInsight 工程版）

> 本指南用于生成 **单一 HTML 设计文档**。  
> 不再生成单独的 Markdown 语义稿。  
> 目标是：**一份 HTML 同时满足人类评审可读性与 AI 语义抓取完整性。**
>
> 如果文档主体是前端视图/交互/状态设计，且不改后端契约，请优先使用 [frontend-design-doc-authoring-guide.md](frontend-design-doc-authoring-guide.md) 与 [frontend-design-doc-template.html](frontend-design-doc-template.html)。本指南更适合系统级/跨层设计。
>
> 同一功能同时改前端与后端时，仍用本指南的 00–07 骨架，并按 [fullstack-authoring.md](fullstack-authoring.md) 补页面文字图、状态矩阵和前后端接口对照。
>
> HTML 模板参见：[design-doc-template.html](design-doc-template.html)

---

## 1. 目标与定位

设计文档的最终产物必须是：

> **一份完整的、可独立打开的 HTML 文档**。

这份文档要同时承担两种职责：

1. **人类评审稿** — 排版清晰、图示直观、结论醒目、风险与边界一眼能看懂
2. **AI 语义稿** — 章节结构固定、术语明确、决策/约束/回滚/验证完整显式

因此：

> **单 HTML，双信息流：视觉流给人看，语义流给 AI 读。**

---

## 2. 核心原则

### 2.1 只生成一份 HTML

- 不再要求生成配套 Markdown 文档
- 所有关键语义必须直接进入 HTML 本体

### 2.2 双流同文档

- **评审流（给人）**：封面、目录、卡片化章节、SVG、风险表格、对比面板
- **语义流（给 AI）**：固定章节、每章 **「语义摘要（AI/审阅共用）」**、关键结论表格化

### 2.3 设计语义评审门禁必须存在

- `00 设计语义评审门禁`
- 明确 **Claude Code** 评审结论（通过 / 不通过）
- **未通过前不得进入实现**

### 2.4 HTML 中的「语义摘要」必须可见

语义流必须直接可见（语义摘要表、决策清单、约束清单等），不能藏在 HTML 注释或隐藏块中。

### 2.5 本工程：WikiInsight 架构与编码约束

**核心原则**：设计方案须与 WikiInsight 分层及后端 OOP 编码规范一致。

**适用范围**：

- **架构层次**：`front_end`（Next.js :3005）→ `back_end`（FastAPI :9300）
- **接口前缀**：业务接口 `/wikiinsight`；登录与模型配置 `/api/auth`、`/api/llm-config`
- **数据目录**：`.wiki_insight/`
- **后端 OOP**：业务逻辑封装在类中，测试文件严格 `test_<被测文件名>.py` 一对一
- **架构对照**：对照 `docs/architecture/README.md`；若系统总图已编写，再打开对应 HTML
- **编码风格**：详见 [coding-style-guide.html](coding-style-guide.html)
- **纯 UI/布局/组件状态问题**：优先走 [frontend-design-doc-authoring-guide.md](frontend-design-doc-authoring-guide.md)
- **全栈问题**：走本指南，并强制补前端文字图、状态矩阵、前后端接口对照

**判定标准**：

- 跨层接口（API 契约）变更须标注 breaking change
- 模块职责边界须写清「做什么 / 不做什么」
- 新增文件头部须含职责、链路位置、当前裁剪范围
- 全栈方案的页面动作必须能在接口对照表里找到对应路径、字段、错误码和页面表现

---

## 3. 文档结构（固定顺序）

```text
00. 设计语义评审门禁
01. 背景概述
02. 整体架构
03. 模块划分
04. 核心流程
05. 关键细节
06. 风险评估
07. 落地计划
```

每章内部须同时有：**人类可读正文** + **语义摘要（AI/审阅共用）**。

章节内容要求：**整体架构**至少给出 front_end → back_end 结构图；**模块划分**写职责边界而非仅列文件名。

全栈方案额外要求：

- **核心流程**画出交互 / 状态文字图，覆盖空页、进行中、结束、失败、离开等本轮状态
- **模块划分**或**核心流程**给出组件状态矩阵
- **关键细节**给出前后端接口对照表，页面字段与接口字段一一对应
- 细则见 [fullstack-authoring.md](fullstack-authoring.md)

---

## 4. 单 HTML 双流写法要求

- 每章有「语义摘要（AI/审阅共用）」表格
- 关键决策显式写出：决策 / 不做 / 风险 / 验证 / 回滚
- 术语全文统一；SVG 图不能替代文字语义

### 4.1 代码段规范（补充）

设计文档中的代码段使用 `.code-block` 组件，并遵守：

- HTML 源码中每行代码独占一行（`.code-block` 已设 `white-space: pre`）
- 每段代码含：角色说明、来源定位（`path/to/file.py:行号`）、WHY 注释
- 语法着色用 `.keyword` / `.string` / `.comment` 等 class，不手写 style
- 详细示例参见 [research-explainer-template.html](research-explainer-template.html)

---

## 5. HTML 视觉要求

单文件 HTML、内嵌 CSS/SVG、章节卡片化、语义摘要显式展示。视觉优先级：结论 → 风险与边界 → 是否允许进入实现。

---

## 6. 标准提示词

```text
请生成一份单一 HTML 技术设计文档（WikiInsight 工程）。

强制要求：
- 只生成一份 HTML，不生成单独 Markdown；
- 同时承担人类评审稿与 AI 语义稿；
- 含「设计语义评审门禁」及 Claude Code 评审结论；
- 评审通过前不允许进入实现；
- 每章含「语义摘要（AI/审阅共用）」，直接可见；
- 关键决策：决策 / 不做 / 风险 / 验证 / 回滚；
- 整体架构须体现 front_end → back_end；
- 后端 OOP 与 API 契约变更须标注 breaking change；
- 纯 UI 问题走 frontend 设计指南；
- 全栈方案仍用本章 00–07，并补页面文字图、状态矩阵、前后端接口对照；
- 章节顺序：00–07（门禁、背景、架构、模块、流程、细节、风险、落地）。

输出文件：docs/design-docs/NN_标题.html 或 D[编号]-[slug].html
```

---

## 7. 文件放置规则

| 文档类型 | 目录 | 命名格式 |
|---------|------|---------|
| 设计方案 HTML | `docs/design-docs/`（默认平铺；主题较多时可建子目录） | `NN_标题.html` 或 `D[编号]-[slug].html` |
| 前端设计方案 HTML | 同上 | 同上；纯 UI/交互问题优先走 frontend 设计指南 |
| 执行计划 HTML | `docs/exec-plan/{模块}/` | `名称-YYYY-MM-DD.html` |

命名示例：`10_定时任务调度.html`、`D01-home-cards.html`

---

## 8. 质量检查

- [ ] 只生成一份 HTML 文档
- [ ] 含设计语义评审门禁，评审通过前禁止进入实现
- [ ] 每章有「语义摘要（AI/审阅共用）」
- [ ] 关键决策已显式写出：决策 / 不做 / 风险 / 验证 / 回滚
- [ ] HTML 有 SVG / 表格 / 对比可视化
- [ ] 跨层 API / 事件协议变更已标注兼容性影响
- [ ] 纯 UI 文档已确认是否应改用 frontend 设计指南
- [ ] 全栈文档已含页面结构文字图、交互 / 状态文字图、组件状态矩阵
- [ ] 全栈文档已含前后端接口对照，页面动作与路径 / 字段 / 错误码 / 页面表现一致
- [ ] 涉前端的验收含 `npm test` 与 `npm run build`

---

*单 HTML 双流工作流；WikiInsight 工程保留前后端分层与后端 OOP 约束。*
