---
name: library-api
description: Central reference for WikiInsight internal libraries, modules, and integration patterns (back_end packages, FastAPI request context, database singletons, routers, error semantics, and team conventions). This skill should be used when implementing or reviewing code that calls project-internal APIs, wiring FastAPI dependencies or middleware, extending persistence, or when the correct usage, boundaries, or gotchas of an internal module are unclear.
---

# 内部库与 API 参考（Library & API）

本技能是**可演进的内部知识库**：把「怎么调、返回什么、禁止什么」从代码里抽成给 Agent 读的说明书。具体接口放在 `references/`；**与某专题强相关的坑与该专题 API 写在同一文件**（文末 **Gotchas（本专题）**），避免单文件无限膨胀占满上下文。根目录 [`gotchas.md`](gotchas.md) 只做**短目录 + 跨模块入口**，不堆长篇。

遵循 skill-creator 的**渐进式披露**：先读本文件的索引与流程，再**只打开与当前任务相关的**单个（或少数几个）reference。

## 何时应使用本技能（触发面刻意做宽）

在下列任一情况**先查本技能再动手**：

- 调用、封装或重构 **本仓库内部模块**（`back_end/*` 任意包），不确定公开函数、单例、副作用或调用顺序。
- 处理 **FastAPI**：依赖注入、中间件、请求级状态、与异步/线程的交互。
- 接触 **数据库访问层**、登录、模型配置等域内子系统，需要约定与边界。
- 需要 **错误语义、权限、枚举取值** 或与前端/代理路径一致的 **HTTP 约定**（见项目 `CLAUDE.md`）。
- **新增或稳定一块能力后**，按下方「结构化扩展规则」补文档。

不必等「和 LLM 相关」才用本技能；`back_end.model` 仅是当前收录的**示例专题**之一。

## 结构化扩展规则（可累加）

每新增一块「值得复用的内部 API 知识」，按同一套结构追加，**禁止**只往一个总 gotchas 里堆条目：

1. **一个 bounded 专题 → 一个 reference 文件**  
   命名建议：`references/<子系统或包路径短名>.md`（如 `database-admin.md`、`back-end-model-llm.md`）。单文件只服务一条清晰的边界（一个包、一层架构或一组强相关 API）。

2. **同一文件内顺序固定**（复制模板即可累加）  
   - 源码锚点（路径、入口符号）  
   - API / 行为说明（表格或列表）  
   - **Gotchas（本专题）**（只写本专题读者会踩的坑；需要联动其他专题时用一句话 + 链接）

3. **索引表加一行**  
   在本文件「知识索引」表中增加：专题名、一句话说明、指向该 reference 的链接。

4. **示例（可选）**  
   `examples/<专题关键词>_*.py`；无代码示例则省略。

5. **根 `gotchas.md`**  
   只维护：**专题 → 文档链接** 的目录表，以及**极少数**无法归属单一 reference 的横切条目（每条最多一两行 + 链接）。**禁止**把各专题详细坑只写在根 gotchas。

6. **加载策略（给 Agent）**  
   - 任务明显只涉及一个专题：**只读该 reference（含其 Gotchas）**。  
   - 跨模块联调（如「路由 + LLM + 上下文」）：读索引中**相关多行**对应文档，仍不必读全部 reference。

这样扩展是**结构化、可累加的**：库变大时，上下文成本随「当前打开的文档数」增长，而非随「全库 gotchas 总长」线性爆炸。

## 知识索引（当前收录）

| 专题 | 说明 | 文档 |
|------|------|------|
| LLM 与模型配置 | `get_chat_llm`、`ChatLLMConfigManager` | [references/back-end-model-llm.md](references/back-end-model-llm.md) |
| 请求上下文与用户 ID | `ContextVar`、`set_current_user_id`、与 FastAPI 生命周期 | [references/fastapi-request-context.md](references/fastapi-request-context.md) |

（后续可追加行：如 `references/database-admin.md`、`references/auth.md` 等。）

## Agent 执行顺序

1. 在 [`gotchas.md`](gotchas.md) **仅当需要找「该读哪份 reference」或横切提醒**时扫一眼（通常可跳过）。
2. 按「知识索引」打开**与任务直接相关**的 `references/*.md`（API + 文末 Gotchas 一并读完）。
3. 需要粘贴调用模板时查看 `examples/` 下对应专题文件。
4. 若 reference 不存在：以源码为准实现，**任务结束后**按「结构化扩展规则」补文档。
5. 读取/解析本仓库源码文件时，优先使用 `back_end/tools/file_utils.py` 中安全函数：
   - 文本：`safe_read_text`
   - YAML：`safe_read_yaml` 或 `read_yaml`
   避免直接 `open(...).read()` 导致编码与 Tab YAML 问题。
6. 新增或修改 `back_end` FastAPI 路由后，必须同步检查 `front_end/next.config.ts` 的 `rewrites()`：
   - 若前端通过 `/wikiinsight/*`、`/api/*` 访问后端，需确认对应前缀已代理到 `SERVER_BASE_URL`；
   - 未同步 rewrites 时，前端通常会出现 404 或命中 Next.js 本地路由。

## 维护约定（与 skill-creator 一致）

- **SKILL.md 保持短小**：只保留索引、流程、扩展规则；细节一律在 reference。
- **新增专题**：新建 `references/<name>.md`（含固定小节含 Gotchas），更新索引表与 `gotchas.md` 目录表一行。
- **禁止**：把大量专题细节只写入根 `gotchas.md`。
