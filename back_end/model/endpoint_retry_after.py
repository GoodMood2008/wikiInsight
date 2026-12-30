"""端点私有限流头 → 标准 retry-after（设计 88 · BUG-20261218-19）。

链路：EndpointThinkingChatOpenAI 异常出口 → 本 Normalizer → SDK ModelCallRetrier。
"""
from __future__ import annotations

import logging
import math
from typing import Any, Mapping, MutableMapping, Optional

from back_end.model.endpoint_thinking_config import (
    EndpointThinkingRule,
    get_endpoint_thinking_config,
)

logger = logging.getLogger(__name__)


def compute_retry_after_seconds(reset_seconds: float, *, margin_seconds: int) -> int:
    """抖动补偿写入值：ceil(reset×4/3)+margin（保证 ×0.75 后仍 ≥ reset）。"""
    if reset_seconds < 0:
        reset_seconds = 0.0
    return int(math.ceil(reset_seconds * 4.0 / 3.0)) + int(margin_seconds)


class RetryAfterHeaderNormalizer:
    """按 base_url 命中规则，把私有头写入 response.headers['retry-after']。"""

    def __init__(self, base_url: str) -> None:
        self._base_url = (base_url or "").strip()

    def normalize(self, exc: BaseException) -> BaseException:
        rule = self._match_rule()
        if rule is None or not rule.retry_after_source_header:
            return exc

        response = getattr(exc, "response", None)
        if response is None:
            return exc
        headers = getattr(response, "headers", None)
        if headers is None or not hasattr(headers, "get"):
            return exc

        if self._has_standard_retry_after(headers):
            return exc

        source = rule.retry_after_source_header
        # httpx.Headers 大小写不敏感；dict 等再试常见变体
        raw = headers.get(source)
        if raw is None:
            raw = headers.get(source.lower()) or headers.get(source.title())
        if raw is None:
            return exc

        try:
            reset = float(str(raw).strip())
        except (TypeError, ValueError):
            return exc

        wait = compute_retry_after_seconds(
            reset, margin_seconds=rule.retry_after_margin_seconds
        )
        self._write_retry_after(response, headers, str(wait))
        return exc

    def _match_rule(self) -> Optional[EndpointThinkingRule]:
        if not self._base_url:
            return None
        try:
            return get_endpoint_thinking_config().match(self._base_url)
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _has_standard_retry_after(headers: Mapping[str, Any]) -> bool:
        return (
            headers.get("retry-after") is not None
            or headers.get("Retry-After") is not None
        )

    @staticmethod
    def _write_retry_after(
        response: Any, headers: Any, value: str
    ) -> None:
        try:
            headers["retry-after"] = value
            return
        except Exception as exc:  # noqa: BLE001 — 不可变等
            logger.debug(
                "retry-after header assign failed, trying copy: %s", exc
            )

        try:
            if isinstance(headers, Mapping):
                copied: MutableMapping[str, Any] = dict(headers)
            else:
                copied = {str(k): v for k, v in headers.items()}
            copied["retry-after"] = value
            response.headers = copied
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "retry-after header normalize skipped (immutable headers): %s",
                exc,
            )
