"""
示例：在「已知用户 ID」场景下使用内部 LLM API（非 HTTP 请求内）。

HTTP 路由内应优先保证 request_context 已设置，或显式传入 work_id。
"""

from back_end.model.chat_llm import get_chat_llm
from back_end.model.chat_llm_config_manager import get_chat_llm_config_manager
from back_end.tools.request_context import set_current_user_id


def example_explicit_work_id():
    # 推荐：不依赖 ContextVar，适合脚本/任务
    llm = get_chat_llm(model_name=None, work_id="your-user-id-here")
    return llm


def example_with_context_var():
    # 演示：先设置再调用（与中间件行为一致）
    set_current_user_id("your-user-id-here")
    try:
        llm = get_chat_llm(model_name=None, work_id=None)
        return llm
    finally:
        set_current_user_id(None)


def example_list_models():
    mgr = get_chat_llm_config_manager()
    dto = mgr.list_user_models("your-user-id-here")
    return dto.default_model_name_alpha, [m.model_name_alpha for m in dto.model_config_list]
