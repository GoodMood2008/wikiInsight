# FastAPI 与请求级用户 ID（ContextVar）

## 机制

- **文件**：`back_end/tools/request_context.py`
- **存储**：`_current_user_id: ContextVar[Optional[str]]`
- **API**：
  - `set_current_user_id(user_id: Optional[str]) -> None`
  - `get_current_user_id() -> Optional[str]`

依赖此上下文的典型消费者：`back_end.model.chat_llm.get_chat_llm`（在 `work_id` 未传时）。其他模块若读取同一 ContextVar，规则相同。

## 推荐接入方式（工程化）

在 **请求进入路由之前** 从可信来源解析用户 ID（如 JWT、Session、网关注入的 Header），再写入 ContextVar；响应返回前恢复，避免泄漏到同进程其它请求。

### 模式 A：HTTP 中间件（示意）

```python
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from back_end.tools.request_context import set_current_user_id

class UserContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # TODO: 替换为真实鉴权解析结果
        uid = request.headers.get("x-user-id")  # 示例
        set_current_user_id(uid)
        try:
            return await call_next(request)
        finally:
            set_current_user_id(None)
```

注意：`ContextVar.set` 在 Python 3.7+ 可配合返回的 `Token` 做更严谨的 `reset`；当前 `request_context` 只封装了 `set`，中间件里 **`finally` 中置 `None`** 是简单可行方案；若存在嵌套设置，可在 `request_context` 中增加基于 `Token` 的辅助函数。

### 模式 B：依赖注入 + 路由子树

对仅需部分路由生效的场景，可用 `Depends` 在入口调用 `set_current_user_id`；仍须注意同一请求内后续异步任务是否脱离上下文。

### 模式 C：后台任务 / 脚本 / 测试

**无 HTTP 请求时**没有中间件：依赖上下文的调用须 **显式传入用户标识**（如 `get_chat_llm(..., work_id=...)`），或在调用前 `set_current_user_id(...)`（测试见 `back_end/tools/test_request_context.py`）。

## 接入情况以仓库为准

实现或排查前请用检索/阅读确认：`main.py` 是否注册中间件、`routers` 是否在入口处设置上下文。文档中的历史结论可能已过期；**以当前分支代码为准**。

## Gotchas（本专题）

1. **中间件 / 依赖未接入则上下文为空**  
   若入口未调用 `set_current_user_id`，依赖 `get_current_user_id()` 的代码（例如 [back-end-model-llm.md](back-end-model-llm.md) 中的 `get_chat_llm`）在省略显式用户参数时会失败——先确认分支是否已接线，勿误判为业务配置损坏。

2. **`ContextVar` 与线程 / `run_in_executor`**  
   新线程或线程池任务默认不继承请求上下文；须在子线程入口设置，或让被调 API 接受显式用户 ID（如 `work_id`）。

3. **`set` 与嵌套**  
   当前封装仅有 `set`；简单中间件可在 `finally` 置 `None`。若出现嵌套设置，考虑在 `request_context` 层暴露基于 `Token` 的 reset，避免恢复错误。
