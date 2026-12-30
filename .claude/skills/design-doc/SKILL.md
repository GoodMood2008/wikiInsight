---
name: design-doc
description: 按 WikiInsight 文档规范编写或更新技术方案 HTML。在用户要写设计文档、技术方案、前端方案、后端/跨层方案、前后端设计，或要改页面、交互、组件状态、新增大功能或跨层功能时使用。内部按纯前端、后端或跨层、全栈分流；全栈仍出一份 HTML，并强制补前端文字图、状态矩阵和前后端接口对照。评审已有方案时交给 doc-review。
---

# 方案设计

本 skill 自包含：方案编写指南、模板、前后端实现约束都在本目录 `references/`。

只产出 `docs/design-docs/` 下的方案 HTML。前后端分流在本 skill 内完成。

先读 [references/route-map.md](references/route-map.md)，再只打开本路由需要的指南和模板。

## 何时使用

- 用户要写、改、补技术方案 / 设计文档 / 前端方案 / 前后端设计
- 改页面、交互、组件状态
- 大功能准备进入计划或编码，但还没有可评审方案

琐碎小改不要新建方案文档。用户要评审、再评审、终审已有方案时，交给 `doc-review`，不要在本 skill 里只出问题清单。

## 先对照架构

写方案前先走 `architecture-design` 的对照步骤：读架构 README，再只打开相关 SSOT。把对照点写进方案。系统骨架若已变化，先更新架构文档，再写本方案。

## 路由

按改动主体选择一条。

1. **纯前端**：只改页面、交互、组件状态、布局，且不改后端 API / 会话等契约。  
   读 [references/frontend-design-doc-authoring-guide.md](references/frontend-design-doc-authoring-guide.md) 与 [references/frontend-design-doc-template.html](references/frontend-design-doc-template.html)。
2. **后端或跨层**：只改 API、数据、鉴权、模型配置，或系统级设计，且没有用户可见页面 / 交互变化。  
   读 [references/design-doc-authoring-guide.md](references/design-doc-authoring-guide.md) 与 [references/design-doc-template.html](references/design-doc-template.html)。
3. **全栈**：同一功能同时改前端与后端，或改页面的同时又改了后端契约。默认仍出 **一份** 跨层方案 HTML。  
   以通用方案指南和模板为主；**必须**再读 [references/frontend-design-doc-authoring-guide.md](references/frontend-design-doc-authoring-guide.md) 与 [references/fullstack-authoring.md](references/fullstack-authoring.md)。不要拆成两份方案，除非用户明确要求。

判定口诀：

- 改了页面，又改了接口、会话、鉴权：走全栈。
- 只改页面文案、布局、组件状态，接口字段和路径都不变：走纯前端。
- 只改后端，页面不出现新控件、新状态、新下载或新锁定：走后端或跨层。

实现约束按需读取，不要一上来就读：

- 方案写到前端目录、CSS Modules、页面路径、测试或构建命令时，读 [references/frontend-guide.md](references/frontend-guide.md)
- 方案写到后端分层、OOP、启动与测试命令时，读 [references/backend-guide.md](references/backend-guide.md)
- 编码风格见 [references/coding-style-guide.html](references/coding-style-guide.html)

## 产出规则

- 只生成一份 HTML，不另写 Markdown 语义稿
- 必须含「设计语义评审门禁」；评审未通过，不进入 `impl-plan`，也不编码
- 每章有可见的「语义摘要（AI/审阅共用）」
- 纯前端与全栈必须画出页面结构文字图、交互 / 状态文字图，并写出前后端接口对照
- 文件落到 `docs/design-docs/`（主题多时可进已有子目录），命名遵循对应指南
- 更新 `docs/design-docs/README.md`；入口级功能同步 `CLAUDE.md` 快速导航
- 产物里的架构链接按输出目录改成相对路径，不要保留 skill 内预览路径

## 停手条件

- 方案 HTML 已落盘，门禁结论已写明
- 用户只要方案时，到此停止，不要擅自写计划或改代码
- 用户要继续落地时，把已通过的方案交给 `impl-plan`
- 用户要评审已落盘方案时，交给 `doc-review`
