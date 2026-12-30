---
name: architecture-design
description: 对照、新增或更新 WikiInsight 架构 SSOT。在用户要写/改架构文档、改系统边界或跨层契约、新增子系统/控制面/端口，或编写方案、计划、页面/跨层功能前需要对照 docs/architecture 时使用。
---

# 架构设计

本 skill 自包含：编写规范与模板在本目录 `references/`。

不写功能方案，不写实施计划。禁止一次读完所有架构 HTML。

## 何时使用

- 用户明确要求写、改、评审架构文档
- 改动触及系统边界、跨层契约、新进程/端口
- 即将写方案或计划，需要先对照现有架构 SSOT

琐碎小改（文案、单点样式、局部 bug 且不改契约）不要走本 skill。

## 必读入口

1. 先读 [references/ssot-map.md](references/ssot-map.md)
2. 再读 `docs/architecture/README.md`
3. 只打开对照表里与本次相关的、且已经存在的架构文

编写或更新架构文档时，再读 [references/architecture-authoring-guide.md](references/architecture-authoring-guide.md)。

## 执行步骤

1. 判定本次是 **只对照**、**更新已有架构**，还是 **新写架构文档**。判定规则以 architecture-authoring-guide 第 2 节为准。
2. 只对照：读 README 与本次相关的已有架构文；若架构正文尚未编写，对照当前骨架（前端 3005、后端 9300、前缀 `/wikiinsight`、数据目录 `.wiki_insight/`），输出对照点。
3. 更新或新写：按指南选择产物类型（系统总图 / 专题架构 / 原则文），用 [references/architecture-doc-template.html](references/architecture-doc-template.html) 落单文件 HTML 到 `docs/architecture/`。
4. 新写或更名后，更新 `docs/architecture/README.md`；系统级导航变化时同步 `CLAUDE.md`。
5. 单次功能怎么做，交给 `design-doc`；怎么落地，交给 `impl-plan`。方案或计划评审交给 `doc-review`。

## 停手条件

- 已给出对照结论，或架构 HTML 与索引已更新
- 不要在本 skill 里写 `docs/design-docs/` 或 `docs/exec-plan/` 正文
- 不要把一次功能设计写进 `docs/architecture/`
