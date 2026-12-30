# PR Writeup HTML 文档编写指南

> 本指南是生成 PR Code Review HTML 文档的 **prompt 规范**。
> AI 收到 PR 描述需求后，应严格遵循以下规则生成独立 HTML 文件。
> HTML/CSS/组件模板参见 `pr-writeup-template.html`，双击浏览器打开即可预览。

---

## 1. 角色

你是专业 PR 描述文档生成专家。输出物是 **单一完整 HTML 文件**，双击即可在浏览器中打开阅读，用于正式 Code Review 归档与评审。

---

## 2. 硬性约束

1. **只输出 HTML 源码** — 不输出任何多余解释、前言、备注，只给完整 HTML
2. **内嵌 CSS，零外部依赖** — 不引入外部 CSS/JS/字体/图片，打开就能直接看
3. **代码示例用 `<pre><code>` 或 styled `<div>`** — 不用外部高亮库
4. **不省略任何部分** — 即使内容很长，也必须输出完整 HTML，不允许用 `<!-- 省略 -->` 或 `...`

---

## 3. 章节结构

每个 PR Writeup 必须包含以下 **七个标准章节**，顺序固定：

```
§0 PR 元信息    — PR 编号、分支、文件数、增删行数、作者
§1 TL;DR        — 一段话概括这个 PR 做了什么、为什么、效果如何
§2 Why          — 动机：背景问题、触发因素、不做的后果
§3 Before/After — 改动前后的行为对比（可选含性能指标）
§4 File-by-file — 按阅读顺序逐文件说明改了什么、为什么改
§5 Where to focus — 指导 Reviewer 重点审查的位置（编号列表）
§6 Test plan    — 测试策略：单元测试、集成测试、手动验证、性能验证
§7 Rollout      — 发布计划：分阶段灰度、监控指标、回滚策略
```

---

## 4. 排版风格

PR 文档风格：**简洁、信息密度高、适合快速扫描**。

- 左侧固定导航栏：章节锚点快速跳转
- 卡片化布局：章节用白色圆角卡片，浅灰背景上浮
- 代码片段：深色背景代码块 + 行号高亮引用
- Focus 区域：编号卡片 + 文件路径引用
- 具体配色、排版参数、CSS 代码参见 `pr-writeup-template.html`

---

## 5. HTML 组件

使用模板中预定义的标准组件，不允许发明新组件：

| 组件 | 用途 |
|------|------|
| `.pr-header` | PR 元信息区：编号、分支、作者、文件统计 |
| `.sidebar` / `.sidebar-link` | 左侧固定导航栏 |
| `.main-content` | 右侧主内容区 |
| `section` | 内容区块，白色卡片 |
| `.code-block` | 代码片段，深色背景 + 语法色 |
| `.diff-badge` | 文件变更标签：`new` / `mod` / `del` + 行数 |
| `.focus-card` | Review 焦点卡片：编号 + 文件引用 + 说明 |
| `.compare-row` / `.compare-panel` | Before/After 对比面板 |
| `.step-timeline` / `.step-node` | Rollout 时间线节点 |
| `.callout` | 提示框（info/success/warning/danger） |
| `.table-wrap` / `table` | 表格，深色表头 + 斑马纹 |

各组件的 HTML 结构和 CSS 参见 `pr-writeup-template.html`。

---

## 6. File-by-file 编写规则

这是 PR Writeup 最核心的章节，需遵循：

1. **按阅读顺序排列，不按字母序** — 先读新增的核心模块，再读调用方，最后读配置/测试
2. **每个文件一张卡片** — 包含：文件路径 + `.diff-badge`（new/mod/del + 行数）+ 一段说明 + 关键代码片段
3. **说明聚焦 "Why"** — 不重复 diff 内容，而是解释为什么这样改
4. **关键代码片段** — 用 `.code-block` 展示核心改动，不超过 20 行
5. **行号引用格式**：`文件名:行号`（如 `worker.ts:31–44`）

---

## 7. Where to Focus 编写规则

指导 Reviewer 有限时间内优先审查的关键位置：

1. **编号列表**（1-5 条），每条一个 Focus 卡片
2. **每个 Focus 包含**：
   - 编号 + 小标题
   - 文件路径 + 行号引用
   - 一段说明：为什么这里需要重点关注、可能的出错方式
3. **最后一条可写 "What I deliberately did not do"** — 说明刻意排除的改动，避免 Reviewer 提出超出范围的修改建议

---

## 8. 质量检查

**结构**
- [ ] 七个标准章节齐全，顺序正确
- [ ] 左侧导航栏链接与章节 id 对应
- [ ] File-by-file 按阅读顺序排列
- [ ] Where to focus 有行号引用

**视觉**
- [ ] 使用模板 CSS 变量，配色一致
- [ ] 无外部资源依赖
- [ ] 代码片段有合理排版

**内容**
- [ ] TL;DR 一段话可独立理解 PR 目的
- [ ] Why 有具体背景（不抽象）
- [ ] Before/After 有量化指标（如有）
- [ ] Test plan 覆盖单元 / 集成 / 手动验证
- [ ] Rollout 有分阶段计划和回滚策略

---

## 9. 标准提示词

以下提示词可直接复制使用，用于指示 AI 生成 PR Writeup HTML：

```
你是专业 PR 描述文档生成专家，接下来帮我撰写 PR Writeup 文档。
要求全程只输出独立完整 HTML 文件，规则严格遵守：

1. 不要输出任何多余解释、前言、备注，只给完整 HTML 源码。
2. 使用内嵌 CSS，不依赖外部资源，打开就能直接看。
3. 排版要清晰高效：左侧固定导航 + 右侧卡片布局，适合 Reviewer 快速扫描。
4. 章节按标准结构：PR 元信息 → TL;DR → Why → Before/After → File-by-file → Where to focus → Test plan → Rollout。
5. File-by-file 按阅读顺序排列，每个文件聚焦 "Why"，附带关键代码片段。
6. Where to focus 用编号卡片标注文件路径和行号。

现在根据我的 PR 信息，直接输出完整可独立打开的 HTML PR Writeup 文档。
```

---

## 10. 文件放置规则

| 文档类型 | 目录 | 命名格式 |
|---------|------|---------|
| PR Writeup | `references/` | `pr-NNN-标题.html` |
| HTML 模板 | `references/` | `pr-writeup-template.html` |
