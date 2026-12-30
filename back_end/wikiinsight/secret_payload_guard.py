"""
SecretPayloadGuard — 检查 workflow / runner 结果是否带出凭据字段。
链路位置：InsightRunWorkflow / TaskRunner 返回前。
当前范围：只看字段名，不把正文里的普通用词当成泄漏。
"""
from __future__ import annotations

from typing import Any, Iterable

_SECRET_KEYS = frozenset({"token", "password", "x-auth-value", "x_auth_value", "access_token"})


class SecretPayloadGuard:
    """结果载荷的字段名检查。"""

    def __init__(self, secret_keys: Iterable[str] | None = None) -> None:
        self._keys = frozenset(k.lower() for k in (secret_keys or _SECRET_KEYS))

    def assert_clean(self, payload: Any) -> None:
        self._walk(payload)

    def _walk(self, node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if str(key).lower() in self._keys:
                    raise RuntimeError("workflow 结果含敏感字段")
                self._walk(value)
            return
        if isinstance(node, (list, tuple)):
            for item in node:
                self._walk(item)
