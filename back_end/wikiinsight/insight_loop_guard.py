"""
InsightLoopGuard — 内层 loop 的 PRE/POST 循环守卫。
链路位置：InsightLoopLoader → HookRegistry → 本类。
当前范围：同签名空转 deny、写工具连败 deny、写路径限制在任务目录。deny 回模型继续。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from langchain_agentx.loop.hook.registry import HookRegistry
from langchain_agentx.loop.hook.types import HookContext, HookEvent, HookResult

_WRITE_TOOLS = frozenset({"write", "edit", "update"})
_WRITE_KEYS = ("path", "file_path", "file", "target_file", "filePath")
_ERROR_MARKERS = ("old_string not found", "has been modified since read", "error")


class InsightLoopGuard:
    """同签名复读与写失败守卫。"""

    def __init__(
        self,
        write_root: Path | str,
        *,
        soft: int = 3,
        escalate: int = 6,
        err_soft: int = 3,
        allow_writes: bool = True,
    ) -> None:
        self._write_root = Path(write_root).resolve()
        self._soft = soft
        self._escalate = escalate
        self._err_soft = err_soft
        self._allow_writes = allow_writes
        self._last_sig: Optional[str] = None
        self._consecutive = 0
        self._err_consecutive = 0
        self.deny_count = 0

    def attach(self, registry: HookRegistry) -> HookRegistry:
        registry.on(HookEvent.PRE_TOOL_USE)(self.on_pre)
        registry.on(HookEvent.POST_TOOL_USE)(self.on_post)
        return registry

    def on_pre(self, ctx: HookContext) -> HookResult:
        tool_name = str(ctx.tool_name or "")
        tool_input = ctx.tool_input if isinstance(ctx.tool_input, dict) else {}
        path_deny = self._check_write_path(tool_name, tool_input)
        if path_deny is not None:
            return path_deny
        if self._err_consecutive >= self._err_soft and self._tool_key(tool_name) in _WRITE_TOOLS:
            self._err_consecutive = 0
            self.deny_count += 1
            return HookResult(
                permission_behavior="deny",
                prevent_continuation=False,
                hook_permission_decision_reason="写工具连续失败，请换路径或先读取再改",
            )
        signature = self._signature(tool_name, tool_input)
        if signature == self._last_sig:
            self._consecutive += 1
        else:
            self._last_sig = signature
            self._consecutive = 1
        if self._consecutive >= self._soft:
            self.deny_count += 1
            tier = "escalate" if self._consecutive >= self._escalate else "soft"
            return HookResult(
                permission_behavior="deny",
                prevent_continuation=False,
                hook_permission_decision_reason=f"同签名连续调用已达 {tier} 阈值，请改做下一步",
            )
        return HookResult(permission_behavior="allow")

    def on_post(self, ctx: HookContext) -> HookResult:
        tool_name = str(ctx.tool_name or "")
        if self._tool_key(tool_name) not in _WRITE_TOOLS:
            self._err_consecutive = 0
            return HookResult()
        text = str(ctx.tool_result or "").lower()
        if any(marker in text for marker in _ERROR_MARKERS):
            self._err_consecutive += 1
        else:
            self._err_consecutive = 0
        return HookResult()

    def _check_write_path(self, tool_name: str, tool_input: dict[str, Any]) -> Optional[HookResult]:
        if self._tool_key(tool_name) not in _WRITE_TOOLS:
            return None
        if not self._allow_writes:
            self.deny_count += 1
            return HookResult(
                permission_behavior="deny",
                prevent_continuation=False,
                hook_permission_decision_reason="报告 loop 只读 wiki，禁止写入",
            )
        raw = ""
        for key in _WRITE_KEYS:
            if tool_input.get(key):
                raw = str(tool_input.get(key))
                break
        if not raw:
            return None
        target = Path(raw)
        if not target.is_absolute():
            target = (self._write_root / target).resolve()
        else:
            target = target.resolve()
        if target != self._write_root and self._write_root not in target.parents:
            self.deny_count += 1
            return HookResult(
                permission_behavior="deny",
                prevent_continuation=False,
                hook_permission_decision_reason="写路径超出任务目录",
            )
        return None

    def _signature(self, tool_name: str, tool_input: dict[str, Any]) -> str:
        try:
            blob = json.dumps(tool_input, ensure_ascii=False, sort_keys=True)
        except TypeError:
            blob = str(tool_input)
        return f"{tool_name}|{blob}"

    def _tool_key(self, name: str) -> str:
        return name.lower().replace("_", "")
