"""
test_insight_loop_loader.py — allow_tools 含 Skill 与 Bash，无 AskUser，缺锚点失败。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from langchain_agentx.loop.hook.types import HookEvent

from back_end.wikiinsight.insight_constants import LINEAGE_ID
from back_end.wikiinsight.insight_loop_loader import InsightLoopAnchorError, InsightLoopLoader


class TestInsightLoopLoader:
    def test_allow_tools_and_no_ask_user(self, tmp_path: Path) -> None:
        loader_factory = InsightLoopLoader()
        loader = loader_factory.build_loader(tmp_path)
        names = set(loader_factory.list_tool_names(loader))
        assert "Skill" in names
        assert "Bash" in names
        loader_factory.assert_no_ask_user(loader)
        policy = loader.policy_config if hasattr(loader, "policy_config") else None
        if policy is not None:
            allow = set(policy.cli_allow_tools)
            assert "Skill" in allow
            assert "Bash" in allow
            assert not any("askuser" in n.lower().replace("_", "") for n in allow)

    def test_hooks_include_pre_tool_use(self, tmp_path: Path) -> None:
        factory = InsightLoopLoader()
        registry, _guard = factory.build_hooks(tmp_path)
        events = factory.hook_events(registry)
        assert HookEvent.PRE_TOOL_USE.value in events
        assert HookEvent.POST_TOOL_USE.value in events

    def test_missing_anchor_fails(self) -> None:
        with pytest.raises(InsightLoopAnchorError):
            InsightLoopLoader().require_anchor("", LINEAGE_ID)
        with pytest.raises(InsightLoopAnchorError):
            InsightLoopLoader().require_anchor("/tmp/task", "")

    def test_config_is_headless_auto_and_audited(self, tmp_path: Path) -> None:
        cfg = InsightLoopLoader().build_config(
            task_dir=tmp_path,
            system_prompt="compile",
            session_id="s1",
        )
        assert cfg.headless is True
        assert cfg.permission_mode == "auto"
        assert cfg.usage_audit_enabled is True
        write_roots = tuple(cfg.workspace.write_roots)
        assert str(tmp_path.resolve()) in write_roots

    def test_report_loop_is_read_only(self, tmp_path: Path) -> None:
        factory = InsightLoopLoader()
        cfg = factory.build_config(
            task_dir=tmp_path,
            system_prompt="report",
            session_id="s-report",
            writable=False,
        )
        assert tuple(cfg.workspace.write_roots) == ()
        loader = factory.build_loader(tmp_path, writable=False)
        policy = loader.policy_config if hasattr(loader, "policy_config") else None
        if policy is not None:
            assert policy.read_only_mode is True
            assert list(policy.write_roots) == []
