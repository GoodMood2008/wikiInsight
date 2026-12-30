# 方案设计路由指针

先判定路由，再只打开对应行。编写规范与模板都在本 skill 的 `references/`。

## 路由表

| 判定 | 编写指南 | 模板 | 产物 |
|------|----------|------|------|
| 纯前端：视图 / 交互 / 状态 / 布局，且不改后端契约 | [frontend-design-doc-authoring-guide.md](frontend-design-doc-authoring-guide.md) | [frontend-design-doc-template.html](frontend-design-doc-template.html) | `docs/design-docs/` |
| 后端或跨层：API / 数据 / 鉴权 / 模型配置 / 系统级，且无用户可见页面变化 | [design-doc-authoring-guide.md](design-doc-authoring-guide.md) | [design-doc-template.html](design-doc-template.html) | 同上 |
| 全栈：同一功能同时改前端与后端 | 通用方案指南为主；**必须**再读 frontend 方案指南与 [fullstack-authoring.md](fullstack-authoring.md) | [design-doc-template.html](design-doc-template.html) | 默认一份跨层 HTML |

全栈不是“有空再补前端”。跨层 HTML 必须含页面文字图、状态文字图、组件状态矩阵、前后端接口对照。细则见 `fullstack-authoring.md`。

## 架构对照

写方案前走 `architecture-design`。项目架构目录：`docs/architecture/README.md`。

## 实现约束（按需）

| 何时读 | 路径 |
|--------|------|
| 方案写到前端目录、样式、页面、测试、构建命令 | [frontend-guide.md](frontend-guide.md) |
| 方案写到后端分层、OOP、启动、测试命令 | [backend-guide.md](backend-guide.md) |
| 编码风格 | [coding-style-guide.html](coding-style-guide.html) |
| 代码段视觉示例 | [research-explainer-template.html](research-explainer-template.html) |

## 下游

- 架构：`architecture-design` skill
- 评审已有方案：`doc-review` skill
- 计划：`impl-plan` skill
- 方案索引：`docs/design-docs/README.md`
