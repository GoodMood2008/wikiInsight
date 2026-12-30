"""
test_insight_loop_guard.py — PRE/POST hook、同签名 deny 回模型。
"""
from __future__ import annotations

from pathlib import Path

from langchain_agentx.loop.hook.registry import HookRegistry
from langchain_agentx.loop.hook.types import HookContext, HookEvent

from back_end.wikiinsight.insight_loop_guard import InsightLoopGuard


class TestInsightLoopGuard:
    def test_attach_registers_pre_and_post(self, tmp_path: Path) -> None:
        registry = HookRegistry()
        InsightLoopGuard(tmp_path).attach(registry)
        events = {str(getattr(spec.event, "value", spec.event)) for spec in registry._specs}
        assert "pre_tool_use" in events
        assert "post_tool_use" in events

    def test_same_signature_denies_without_stopping(self, tmp_path: Path) -> None:
        guard = InsightLoopGuard(tmp_path, soft=3)
        ctx = HookContext(
            event=HookEvent.PRE_TOOL_USE,
            state={},
            tool_name="Read",
            tool_input={"path": "wiki/index.md"},
        )
        last = None
        for _ in range(3):
            last = guard.on_pre(ctx)
        assert last is not None
        assert last.permission_behavior == "deny"
        assert last.prevent_continuation is False

    def test_report_guard_denies_writes(self, tmp_path: Path) -> None:
        guard = InsightLoopGuard(tmp_path, allow_writes=False)
        ctx = HookContext(
            event=HookEvent.PRE_TOOL_USE,
            state={},
            tool_name="Write",
            tool_input={"path": "wiki/index.md"},
        )
        result = guard.on_pre(ctx)
        assert result.permission_behavior == "deny"
