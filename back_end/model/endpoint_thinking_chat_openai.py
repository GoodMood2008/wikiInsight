"""按 base_url 覆盖 thinking payload；私有限流头归一化（设计 87 §05/§07 · 88 §06）。"""
from __future__ import annotations

import copy
import dataclasses
from collections.abc import AsyncIterator
from typing import Any, Mapping

from langchain_core.language_models import LanguageModelInput
from langchain_agentx.provider import CompatibleChatOpenAI

from back_end.model.endpoint_retry_after import RetryAfterHeaderNormalizer
from back_end.model.endpoint_thinking_config import (
    EndpointThinkingRule,
    get_endpoint_thinking_config,
)


def _deep_merge_dict(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    """浅层 + 一层 dict 深合并；overlay 覆盖同名非 dict 值。"""
    out = dict(base)
    for key, value in overlay.items():
        existing = out.get(key)
        if isinstance(existing, dict) and isinstance(value, dict):
            out[key] = _deep_merge_dict(existing, value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def _extract_thinking_intent(
    kwargs: Mapping[str, Any], payload: Mapping[str, Any]
) -> Any | None:
    """从 invoke kwargs 或 payload.extra_body 取 SDK thinking 意图；无则 None。"""
    if "thinking" in kwargs and kwargs.get("thinking") is not None:
        return kwargs.get("thinking")
    extra = payload.get("extra_body")
    if isinstance(extra, Mapping) and extra.get("thinking") is not None:
        return extra.get("thinking")
    return None


def _intent_enabled(thinking: Any) -> bool:
    if isinstance(thinking, bool):
        return bool(thinking)
    if isinstance(thinking, Mapping):
        return thinking.get("type") != "disabled"
    return True


def apply_llm_thinking_to_config(config: Any, llm: Any) -> Any:
    """把 llm.thinking_enabled 写入 AgentLoopConfig.prompt.thinking_generation_enabled。"""
    try:
        from langchain_agentx.loop.config.loop_config import (
            AgentLoopConfig,
            PromptConfig,
        )
    except Exception:  # noqa: BLE001
        return config
    if not isinstance(config, AgentLoopConfig):
        return config
    enabled = bool(getattr(llm, "thinking_enabled", True))
    prompt = config.prompt
    if not isinstance(prompt, PromptConfig):
        return config
    if prompt.thinking_generation_enabled == enabled:
        return config
    return dataclasses.replace(
        config,
        prompt=dataclasses.replace(prompt, thinking_generation_enabled=enabled),
    )


class EndpointThinkingChatOpenAI(CompatibleChatOpenAI):
    """CompatibleChatOpenAI 子类：特殊网关 thinking 参数覆盖 + Retry-After 归一化。

    thinking_enabled：模型级开关，供 Loop 注入 PromptConfig；不进 HTTP。
    """

    thinking_enabled: bool = True

    def _resolve_base_url(self) -> str:
        for attr in ("openai_api_base", "base_url"):
            value = getattr(self, attr, None)
            if value:
                return str(value)
        return ""

    def _normalize_retry_after(self, exc: BaseException) -> BaseException:
        return RetryAfterHeaderNormalizer(
            self._resolve_base_url()
        ).normalize(exc)

    def _generate(self, *args: Any, **kwargs: Any) -> Any:
        try:
            return super()._generate(*args, **kwargs)
        except Exception as exc:
            # 原地写头后裸 raise，保留同一异常对象与原 traceback
            self._normalize_retry_after(exc)
            raise

    async def _agenerate(self, *args: Any, **kwargs: Any) -> Any:
        try:
            return await super()._agenerate(*args, **kwargs)
        except Exception as exc:
            self._normalize_retry_after(exc)
            raise

    async def _astream(self, *args: Any, **kwargs: Any) -> AsyncIterator[Any]:
        try:
            async for item in super()._astream(*args, **kwargs):
                yield item
        except Exception as exc:
            self._normalize_retry_after(exc)
            raise

    def _get_request_payload(
        self,
        input_: LanguageModelInput,
        *,
        stop: list[str] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        payload = super()._get_request_payload(input_, stop=stop, **kwargs)

        base_url = self._resolve_base_url()
        if not base_url:
            return payload

        try:
            rule = get_endpoint_thinking_config().match(base_url)
        except Exception:  # noqa: BLE001 — 启动已 fail-fast；运行期匹配失败不挡请求
            return payload
        if rule is None:
            return payload

        thinking = _extract_thinking_intent(kwargs, payload)
        if thinking is None:
            # 无 thinking 意图（连通性测试等）→ 不改写
            return payload

        return self._apply_rule_override(
            payload, rule, enabled=_intent_enabled(thinking)
        )

    @staticmethod
    def _apply_rule_override(
        payload: dict[str, Any],
        rule: EndpointThinkingRule,
        *,
        enabled: bool,
    ) -> dict[str, Any]:
        # 清掉 SDK 标准 thinking / effort 混杂字段
        payload.pop("thinking", None)
        payload.pop("effort", None)
        payload.pop("reasoning_effort", None)
        payload.pop("reasoning", None)

        extra_raw = payload.get("extra_body")
        if isinstance(extra_raw, Mapping):
            extra: dict[str, Any] = dict(extra_raw)
        else:
            extra = {}
        extra.pop("thinking", None)

        branch_extra = (
            rule.enabled_extra_body if enabled else rule.disabled_extra_body
        )
        branch_effort = (
            rule.enabled_reasoning_effort
            if enabled
            else rule.disabled_reasoning_effort
        )
        extra = _deep_merge_dict(extra, branch_extra)
        if extra:
            payload["extra_body"] = extra
        elif "extra_body" in payload:
            payload.pop("extra_body", None)

        if branch_effort is not None:
            payload["reasoning_effort"] = branch_effort
        else:
            payload.pop("reasoning_effort", None)

        return payload
