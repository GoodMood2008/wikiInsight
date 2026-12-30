"""
chat_llm.py — 问答/通用路径构造 EndpointThinkingChatOpenAI。

采样：设计 87 §05b · 不再全局注入 repetition_penalty；top_p 不兜底 0.5。
流式用量：stream_usage=True，自定义 base_url 也请求 include_usage。
"""
import os

from pathlib import Path
from typing import Any

from back_end.model.chat_llm_config_manager import get_chat_llm_config_manager
from back_end.model.endpoint_thinking_chat_openai import EndpointThinkingChatOpenAI
from back_end.tools.request_context import get_current_user_id
from langchain_agentx.provider.model_profile import ModelProfileRegistry
from back_end.tools.logging_config import setup_logging
import logging

setup_logging()
logger = logging.getLogger(__name__)


def chat_llm_extra_body() -> dict[str, Any]:
    """网关透传体；设计 87 起为空（不再全局 repetition_penalty）。"""
    return {}


def chat_llm_default_headers() -> dict[str, str] | None:
    """网关 HTTP 默认头。设环境变量 UAC_APP_ID 时附带 X-UAC-APP-ID；未设则不传。"""
    app_id = (os.environ.get("UAC_APP_ID") or "").strip()
    if not app_id:
        return None
    return {"X-UAC-APP-ID": app_id}


def _apply_proxy_policy(use_proxy: bool) -> None:
    """根据模型配置决定是否保留系统代理环境变量。

    use_proxy=False（默认）：清除所有代理变量，请求直连。
    use_proxy=True：保留系统代理变量，但移除 socks:// 协议的 all_proxy（httpx 不支持）。
    """
    if not use_proxy:
        os.environ.pop("http_proxy", None)
        os.environ.pop("https_proxy", None)
        os.environ.pop("all_proxy", None)
        os.environ.pop("HTTP_PROXY", None)
        os.environ.pop("HTTPS_PROXY", None)
        os.environ.pop("ALL_PROXY", None)
        return
    # use_proxy=True：保留代理，但清除 socks:// 协议（httpx 不支持）
    for key in ("all_proxy", "ALL_PROXY"):
        value = os.environ.get(key)
        if value and value.strip().lower().startswith("socks://"):
            os.environ.pop(key, None)


def get_chat_llm(model_name=None, work_id=None):
    """
    获取聊天LLM实例

    Args:
        model_name: 模型名称，如果为None则使用默认模型
        work_id: 用户ID，如果为None则从ContextVar读取，再为None则使用默认值

    Returns:
        EndpointThinkingChatOpenAI: LLM实例
    """

    # 默认情况是从ContextVar中获取用户ID
    user_id = work_id
    if not user_id:
        user_id = get_current_user_id()
    # 从配置管理器获取LLM配置
    if not user_id:
        error_msg = "Please check in your login status"
        logger.error(error_msg)
        raise ValueError(error_msg)

    manager = get_chat_llm_config_manager()
    # 如果model_name为None则获取默认的模型名称
    if not model_name:
        user_models = manager.list_user_models(user_id)
        model_name = user_models.default_model_name_alpha

    # 获取模型配置
    llm_config = manager.get_model_config(user_id, model_name)

    # 根据模型配置决定是否使用代理
    _apply_proxy_policy(bool(llm_config.get("use_proxy", 0)))

    # 从 model_profiles.yaml 加载模型能力参数；文件不存在时走 registry 内置 defaults
    _project_root = Path(__file__).resolve().parents[2]
    _yaml_path = _project_root / ".langchain_agentx" / "provider" / "model_profiles.yaml"
    if _yaml_path.is_file():
        registry = ModelProfileRegistry.from_files(
            agent_home_dir=_project_root / ".langchain_agentx",
        )
    else:
        logger.warning("model_profiles.yaml not found: %s, using defaults", _yaml_path)
        registry = ModelProfileRegistry()
    profile = registry.get(llm_config["model_name"])

    llm = EndpointThinkingChatOpenAI(
        model=llm_config["model_name"],
        temperature=profile.default_temperature,
        max_tokens=profile.max_output_tokens,
        top_p=profile.default_top_p,
        api_key=llm_config["open_api_key"],
        base_url=llm_config["base_url"],
        streaming=True,
        stream_usage=True,
        extra_body=chat_llm_extra_body(),
        default_headers=chat_llm_default_headers(),
        thinking_enabled=bool(llm_config.get("thinking_enabled", 1)),
    )

    logger.info(
        "Created ChatLLM with model: %s, base_url: %s, thinking_enabled=%s",
        llm_config["model_name"],
        llm_config["base_url"],
        bool(llm_config.get("thinking_enabled", 1)),
    )
    return llm


def test_chat_llm(user_id: str, model_name_alpha: str, timeout: int = 10) -> tuple[bool, str]:
    """
    测试指定用户的 LLM 配置是否正常工作

    Args:
        user_id: 用户ID
        model_name_alpha: 模型别名（model_name_alpha）
        timeout: 超时时间（秒），默认10秒

    Returns:
        tuple[bool, str]: (是否成功, 失败原因或成功消息)
            - 成功: (True, "测试成功" 或空字符串)
            - 失败: (False, "失败原因描述")
    """
    try:
        # 1. 验证参数
        if not user_id or not user_id.strip():
            return False, "用户ID不能为空"

        if not model_name_alpha or not model_name_alpha.strip():
            return False, "模型别名不能为空"

        # 2. 获取模型配置
        try:
            manager = get_chat_llm_config_manager()
            llm_config = manager.get_model_config(user_id, model_name_alpha)
        except ValueError as e:
            return False, f"获取模型配置失败: {str(e)}"
        except Exception as e:
            logger.error(f"获取模型配置时发生异常: {e}", exc_info=True)
            return False, f"获取模型配置时发生异常: {str(e)}"

        # 2.5 根据模型配置决定是否使用代理
        _apply_proxy_policy(bool(llm_config.get("use_proxy", 0)))

        # 3. 创建 LLM 实例
        try:
            _project_root = Path(__file__).resolve().parents[2]
            _yaml_path = _project_root / ".langchain_agentx" / "provider" / "model_profiles.yaml"
            if _yaml_path.is_file():
                registry = ModelProfileRegistry.from_files(
                    agent_home_dir=_project_root / ".langchain_agentx",
                )
            else:
                registry = ModelProfileRegistry()
            profile = registry.get(llm_config["model_name"])

            llm = EndpointThinkingChatOpenAI(
                model=llm_config["model_name"],
                temperature=profile.default_temperature,
                max_tokens=profile.max_output_tokens,
                top_p=profile.default_top_p,
                api_key=llm_config["open_api_key"],
                base_url=llm_config["base_url"],
                streaming=False,  # 测试时禁用流式输出
                stream_usage=True,
                timeout=timeout,  # 设置超时
                extra_body=chat_llm_extra_body(),
                default_headers=chat_llm_default_headers(),
                thinking_enabled=bool(llm_config.get("thinking_enabled", 1)),
            )
        except Exception as e:
            logger.error(f"创建 LLM 实例失败: {e}", exc_info=True)
            return False, f"创建 LLM 实例失败: {str(e)}"

        # 4. 发送测试消息
        try:
            from langchain_core.messages import HumanMessage
            test_message = HumanMessage(content="Hello")

            # 调用 LLM（同步调用，带超时控制）
            response = llm.invoke([test_message])

            # 验证响应
            if not response or not hasattr(response, 'content'):
                return False, "LLM 返回的响应格式不正确"

            if not response.content or not response.content.strip():
                return False, "LLM 返回的响应内容为空"

            logger.info(f"LLM 测试成功: user_id={user_id}, model={model_name_alpha}, response_length={len(response.content)}")
            return True, "测试成功"

        except Exception as e:
            error_msg = str(e)
            logger.error(f"调用 LLM 失败: {error_msg}", exc_info=True)

            # 根据错误类型提供更友好的错误信息
            if "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
                return False, f"请求超时（{timeout}秒），请检查网络连接或 API 服务是否正常"
            elif "401" in error_msg or "unauthorized" in error_msg.lower():
                return False, "API Key 无效或未授权，请检查 OPEN_API_KEY 是否正确"
            elif "404" in error_msg or "not found" in error_msg.lower():
                return False, "API 端点不存在，请检查 BASE_URL 是否正确"
            elif "connection" in error_msg.lower() or "network" in error_msg.lower():
                return False, f"网络连接失败: {error_msg}"
            else:
                return False, f"调用 LLM 失败: {error_msg}"

    except Exception as e:
        logger.error(f"测试 LLM 时发生未预期的异常: {e}", exc_info=True)
        return False, f"测试过程中发生异常: {str(e)}"


if __name__ == "__main__":
    # 测试 ChatLLM
    print("=" * 80)
    print("测试 ChatLLM")
    print("=" * 80)
    llm = get_chat_llm('nebulacoder-v8.0', '10041713')
    from langchain_core.messages import SystemMessage, HumanMessage
    system_prompt = "我是一个代码专家"
    user_prompt = "帮我思考一下，1+1等于几"
    # 测试模型
    print("\n调用 LLM...")
    response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
    print(f"\n响应: {response.content}")
    print("\n" + "=" * 80)
    print("✅ 测试完成！")
    print("=" * 80)
