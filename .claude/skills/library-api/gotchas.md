# Gotchas 目录（路由用，保持短小）

本文件**不**堆叠各模块的详细坑，避免技能变大后「一打开就占满上下文」。  
**默认规则**：只改 / 只查某一专题时，**只读该专题的 `references/*.md`**（文末 **Gotchas（本专题）**）；需要跨模块联调时再读多个 reference。

## 专题 → 详细 Gotchas 位置

| 专题 | 文档（API 说明与同主题坑在同一文件） |
|------|----------------------------------------|
| LLM、`back_end.model` | [references/back-end-model-llm.md](references/back-end-model-llm.md) → 文末 Gotchas |
| 请求上下文、FastAPI | [references/fastapi-request-context.md](references/fastapi-request-context.md) → 文末 Gotchas |

## 仅当「跨模块」时额外打开

- 同一需求同时动 **上下文 + LLM**（例如路由里首次接 `get_chat_llm`）：读上表**两行**对应文档即可，仍不必通读全库。
- 真正**横切**多包的约定（若以后出现）：在下方「全局」用**一句话 + 链接」**追加，禁止在此写长段落。

## 全局（横切，尽量保持极少）

_（暂无；有则每条不超过两行，并指向具体 reference。）_
