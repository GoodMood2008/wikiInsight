# 实施计划编写指南（单 HTML 双流版，WikiInsight 工程版）

> 本指南用于生成 **单一 HTML 实施计划文档**。  
> 不再生成独立的 Markdown 计划稿。  
> 目标是：**一份 HTML 同时满足人类执行评审可读性与 AI 语义抓取完整性。**
>
> HTML 模板参见：[implementation-plan-template.html](implementation-plan-template.html)

---

## 1. 目标与定位

实施计划的最终产物必须是：

> **一份完整的、可独立打开的 HTML 文档。**

**本工程特定背景**：

- 项目为 **WikiInsight**：Next.js 前端（:3005）+ FastAPI 后端（:9300）
- 后端 OOP 风格，业务逻辑封装在类中
- 架构对照：先读 `docs/architecture/README.md`；系统总图编写后再引用对应 HTML

文档同时承担：

1. **人类执行评审稿** — 阶段清晰、风险可见、验收可核对、下一步可执行
2. **AI 语义稿** — 阶段边界固定、门禁/风险/回滚/验收显式结构化

> **单 HTML，双信息流：执行流给人看，语义流给 AI 读。**

---

## 2. 核心原则

### 2.1 只生成一份 HTML

不再要求配套 Markdown；所有执行语义直接进入 HTML 本体。

### 2.2 双流同文档

- **执行流**：封面、进度、Phase 任务清单、风险、验收、时间估算、下一步
- **语义流**：每章 **「语义摘要（AI/审阅共用）」**；目标/边界/不做/风险/验收/回滚显式写出

### 2.3 设计语义评审门禁（强制）

- `00 设计语义评审门禁`
- **Claude Code** 对计划语义的评审结论
- **未通过前不得进入实现**
- **故障修复旁路**：可以没有完整方案 HTML。门禁写故障前置与根因，不因缺少方案评审结论停手。若修复会改系统边界、跨层契约或用户可见行为，再补方案评审

### 2.4 语义信息必须可见

语义摘要必须直接可见，不能藏在 HTML 注释或隐藏块中。

---

## 3. 文档结构（固定顺序）

```text
00. 设计语义评审门禁
01. 执行进度总览
02. 总体目标
03. 实施阶段
04. 风险与应对
05. 验收标准
06. 时间估算
07. 下一步行动
```

每章须同时有：人类可读正文 + 语义摘要（AI/审阅共用）。

---

## 4. 单 HTML 双流写法要求

- 每章有语义摘要表
- 关键结论显式化：目标 / 不做 / 风险 / 验收 / 回滚 / 下一步
- Phase 结构一致；验收用清单/表格；风险配回滚
- 可视化不能替代文字语义

---

## 5. 本工程硬约束（必须体现在 HTML 中）

### 5.1 OOP 组织代码

- 每个职责域至少有一个明确协作者类（Loader、Parser、Builder、Service 等）
- 不接受函数堆叠式主实现
- 详见 [coding-style-guide.html](coding-style-guide.html)

### 5.2 新增文件头部说明

职责、链路位置、当前裁剪范围（Python/TypeScript 文件头注释）。

### 5.3 先理解再动手

- 每个 Phase 须有「梳理现有实现」步骤
- 未完成对现有代码的理解，不进入编码

### 5.4 设计文档先行

- 功能改进涉及架构变更、新增核心模块时，优先编写/更新设计文档
- 不允许先写代码再回补设计说明
- **故障修复旁路**：可以没有完整方案 HTML。前置是故障现象、`docs/bug/` 故障单或 `fault-diagnose` 根因结论。不要因为缺少设计文档就停止写计划。若修复会改系统边界、跨层契约或用户可见行为，再补方案

### 5.5 架构对照（强制）

- 架构对照：先读 `docs/architecture/README.md`；系统总图编写后再引用对应 HTML
- 每个 Phase 须先列「架构对照点（文件 + 类/函数）」

### 5.6 Phase 结构模板

```html
<div class="phase">
  <h3>Phase X：… <span class="phase-status pending">⏸️ 待实施</span></h3>
  <div class="phase-goal"><strong>目标：</strong>…</div>
  <div class="task-group">
    <div class="task-group-title">梳理现有实现</div>
    <label class="task"><input type="checkbox"> xxx.py：当前职责与调用关系</label>
  </div>
  <div class="task-group ref">
    <div class="task-group-title">架构对照点（本 Phase 对照点）</div>
    <label class="task"><input type="checkbox"> docs/architecture/README.md</label>
    <label class="task"><input type="checkbox"> back_end/xxx/yyy.py: ClassName</label>
  </div>
  <div class="task-group">…任务清单…</div>
  <div class="task-group verify">
    <label class="task"><input type="checkbox"> pytest back_end/xxx/test_xxx.py -v（全绿）</label>
    <label class="task"><input type="checkbox"> cd front_end && npm run build（如涉前端）</label>
  </div>
</div>
```

### 5.7 验收命令（强制）

每个 Phase verify 须含可执行命令，不能仅写「自测通过」：

- 后端：`pytest back_end/<目录>/test_<模块>.py -v` 或 `pytest back_end/ -v`
- 前端（如适用）：`cd front_end && npm run build`

### 5.8 最后阶段收尾文档（强制）

实施计划的**最后一个 Phase**必须包含收尾文档任务，并作为该阶段 verify 的一部分。先判定本次改动类型，再选文档：

| 改动类型 | 收尾文档 | 命名 |
|----------|----------|------|
| 功能改进 / 新功能 / 行为变化 | `docs/release/YYYY-MM-DD-<主题>.md` | 与 `docs/release/README.md` 一致 |
| 故障修复 | `docs/bug/<主题>-YYYY-MM-DD.md` | 新单用此格式；旧文件名保持原样，不回改 |
| 同一计划既有功能改进又有故障修复 | 两份都写 | 各按上表 |

判定口径：

- 功能改进：新增能力、改用户可见行为、改契约、改交互。走 `docs/release/`。
- 故障修复：修已有错误行为、回归、现场缺陷。走 `docs/bug/`。
- 不要用 release 代替 bug 单，也不要用 bug 单代替 release。
- 琐碎小改若本来就不建计划，本条不适用。一旦建了实施计划，最后阶段必须带收尾文档。

`docs/release/` 正文至少覆盖：元信息表（日期、状态、影响范围、设计、实施计划、前置版本）→ 概述 → 用户可感知变化 → 代码落点 → 验收 → 回滚。写完后更新 `docs/release/README.md` 索引。

`docs/bug/` 正文至少覆盖：状态、组件、严重度、发现、一句话、现象、定位、修复、验收。新单文件名用 `<主题>-YYYY-MM-DD.md`。写完后更新 `docs/bug/README.md` 索引。计划最后阶段须勾选「bug 单已落盘」。

最后阶段 verify 示例：

```html
<div class="task-group verify">
  <label class="task"><input type="checkbox"> 功能改进：已写 docs/release/YYYY-MM-DD-主题.md，并更新 docs/release/README.md</label>
  <label class="task"><input type="checkbox"> 故障修复：已写 docs/bug/主题-YYYY-MM-DD.md，并更新 docs/bug/README.md</label>
</div>
```

按本次判定只保留适用的那一行；两者都有则两行都保留。

---

## 6. HTML 视觉要求

单文件 HTML、内嵌 CSS/SVG、可点击复选框、语义摘要显式展示。

---

## 7. 标准提示词

```text
请生成一份单一 HTML 实施计划（WikiInsight 工程）。

强制要求：
- 只生成一份 HTML，不生成 Markdown；
- 人类执行评审稿 + AI 语义稿合一；
- 功能改进含设计语义评审门禁及 Claude Code 结论；评审通过前禁止实现；
- 故障修复可以没有完整方案，但须写明故障前置与根因；
- 每章含「语义摘要（AI/审阅共用）」，直接可见；
- 含复选框、SVG 依赖图、风险表格；
- 写出目标、边界、风险、验收、回滚、下一步；
- 每 Phase 含架构对照点与「梳理现有实现」；
- verify 须含 pytest / npm run build 等可执行命令；
- 最后一个 Phase 含收尾文档：功能改进写 docs/release，故障修复写 docs/bug；
- 章节顺序 00–07。

输出文件：docs/exec-plan/{模块}/名称-YYYY-MM-DD.html
```

---

## 8. 文件放置规则

| 文档类型 | 目录 | 命名格式 |
|------|------|------|
| 实施计划 HTML | `docs/exec-plan/` 或 `docs/exec-plan/{模块}/` | `名称-YYYY-MM-DD.html` |
| 执行跟踪 | `docs/exec-plan/{模块}/` | `名称-todo.html` |
| 已完成 | `docs/exec-plan/completed/` | `名称-YYYY-MM-DD.html` |
| 功能改进收尾 | `docs/release/` | `YYYY-MM-DD-<主题>.md` |
| 故障修复收尾 | `docs/bug/` | `<主题>-YYYY-MM-DD.md` |

模块目录示例：`active/`

---

## 9. 质量检查

- [ ] 只生成一份 HTML
- [ ] 功能改进含设计语义评审门禁，评审通过前禁止实现；故障修复已写明故障前置，不因缺少方案 HTML 停手
- [ ] 每章有语义摘要（AI/审阅共用）
- [ ] 关键结论：目标 / 不做 / 风险 / 验收 / 回滚 / 下一步
- [ ] 有复选框、SVG、风险表
- [ ] 每 Phase 有架构对照点、梳理现有实现、verify 含 pytest / build
- [ ] 最后阶段含收尾文档：功能改进 → `docs/release/`；故障修复 → `docs/bug/`
- [ ] OOP 组织、文件头部说明、设计文档先行 已体现

---

*单 HTML 双流工作流；WikiInsight 工程定制。*
