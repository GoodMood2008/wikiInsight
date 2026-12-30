---
name: impl-plan
description: 按 WikiInsight 文档规范编写或更新实施计划 HTML。在用户要写实施计划、执行计划、Phase 验收，或大功能方案已通过、故障修复准备开工、编码前核对当天计划和验收点时使用。计划最后阶段须含收尾文档：功能改进写 docs/release，故障修复写 docs/bug。评审已有计划时交给 doc-review。
---

# 实施计划

本 skill 自包含：计划编写指南、模板、编码风格在本目录 `references/`。

计划正文只产出 `docs/exec-plan/` 下的 HTML。最后阶段按改动类型另写收尾文档：功能改进 → `docs/release/`，故障修复 → `docs/bug/`。

先读 [references/plan-sources.md](references/plan-sources.md)，再打开计划指南和模板。

## 何时使用

- 用户要写、改、核对实施计划 / 执行计划
- 大功能方案已通过，准备开工
- 故障修复准备开工，前置是故障现象、`docs/bug/` 故障单或 `fault-diagnose` 根因结论
- 每天编码前，需要确认当天计划是否缺验收点

琐碎小改不要新建计划文档。`CLAUDE.md` 规定：预计至少 1 天计算量的新功能必须先有 `docs/exec-plan/active/` 计划。用户要评审、再评审、终审已有计划时，交给 `doc-review`，不要在本 skill 里只出问题清单。

## 执行步骤

1. 判定本次是功能改进还是故障修复。
   - **功能改进**：确认对应方案文档已存在，且设计语义评审允许进入实现。没有方案或评审未通过，停止并回到 `design-doc`。
   - **故障修复**：可以没有完整方案 HTML。前置是故障现象、已有或即将写的 `docs/bug/` 故障单，或 `fault-diagnose` 的根因结论。不要因为缺少设计 HTML 就停住。若修复会改系统边界、跨层契约或用户可见行为，再补 `design-doc`。
2. 读 [references/implementation-plan-authoring-guide.md](references/implementation-plan-authoring-guide.md) 与 [references/implementation-plan-template.html](references/implementation-plan-template.html)。
3. 对照架构：走 `architecture-design` 的对照步骤，每个 Phase 列出架构对照点。
4. 按指南写单文件 HTML：门禁、00–07 章节、Phase 复选框、风险与回滚。编码风格对照 [references/coding-style-guide.html](references/coding-style-guide.html)。
5. 每个 Phase 必须有「梳理现有实现」、可执行验收命令（后端 pytest，涉前端则 `npm run build`）。
6. 新计划默认落到 `docs/exec-plan/active/`；已有模块目录则跟现有目录。产物内架构链接按输出目录改成相对路径。更新 `docs/exec-plan/README.md` 当前活跃任务表。
7. 判定收尾文档，并写进**最后一个 Phase**：功能改进写 `docs/release/`；故障修复写 `docs/bug/`；同一计划两者都有则两份都写。命名与结构见编写指南第 5.8 节。故障修复还须更新 `docs/bug/README.md`。最后阶段未完成收尾文档，计划不算结束。
8. 编码前再核一遍计划是否变更、验收点是否齐全。通过后才改代码。测试、质量检查、提交分别交给现有 `unit-test`、`quality-check`、`git-commit`。故障定位交给 `fault-diagnose`。

## 停手条件

- 计划 HTML 已落盘，门禁结论已写明，最后阶段已写明 release 或 bug 收尾文档
- 功能改进在方案评审未通过前不编码；故障修复在根因未确认前不编码
- 最后阶段的收尾文档未落盘前，不把计划标成完成
- 不要在本 skill 里重写方案文档，除非发现方案与计划冲突，那时先回 `design-doc`
- 用户要评审已落盘计划时，交给 `doc-review`
