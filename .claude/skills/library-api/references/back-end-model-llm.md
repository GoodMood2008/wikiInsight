# back_end.model — LLM 与配置管理

源码根：`back_end/model/`。

## `get_chat_llm(model_name=None, work_id=None)`

- **文件**：`chat_llm.py`
- **作用**：按用户解析模型配置，返回聊天模型实例。
- **用户 ID 解析**：`user_id = work_id or get_current_user_id()`；若仍为空则 `ValueError("Please check in your login status")`。
- **模型名**：若 `model_name` 为空，则取该用户的 `default_model_name_alpha`。

## `get_chat_llm_config_manager() -> ChatLLMConfigManager`

- **文件**：`chat_llm_config_manager.py`
- **数据源**：仅 `LLMConfigDatabase`（本地 SQLite）。

| 方法 | 说明 |
|------|------|
| `list_user_models(user_id)` | 返回可见模型列表与默认别名 |
| `get_model_config(user_id, model_name_alpha)` | 返回模型配置字典 |
| `set_default_model` / `create_model_config` / `update_model_config` / `delete_model_config` | 默认模型与 CRUD |

## `test_chat_llm(user_id, model_name_alpha, timeout=10) -> tuple[bool, str]`

同步探测配置是否可用。设置页「测试」走这条链路。

## 包导出

`back_end/model/__init__.py` 当前 `__all__ = []`，请按模块路径 import，例如 `from back_end.model.chat_llm import get_chat_llm`。

## Gotchas（本专题）

1. **用户 ID 不会凭空出现**：省略 `work_id` 时，须由 HTTP 链事先设置上下文，见 [fastapi-request-context.md](fastapi-request-context.md)。
2. **默认模型与可见性**：无可见模型时会 `ValueError`；非 public 且非本人配置会拒绝访问。
3. **当前没有并发通道池**：`runtime/` 与多 API 探测已从 MVP 去掉，设置页只做模型 CRUD 与连通测试。
