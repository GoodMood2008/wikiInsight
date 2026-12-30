"""
test_usage_audit_switch.py — 缺省打开计费，环境变量 0 关闭。
"""
from __future__ import annotations

from langchain_agentx.loop.config.loop_config import AgentLoopConfig, PromptConfig

from back_end.wikiinsight.usage_audit_switch import UsageAuditSwitch


class TestUsageAuditSwitch:
    def test_default_enabled(self, monkeypatch) -> None:
        monkeypatch.delenv("LANGCHAIN_AGENTX_USAGE_AUDIT", raising=False)
        cfg = AgentLoopConfig(prompt=PromptConfig(system="x"))
        applied = UsageAuditSwitch.apply(cfg)
        assert applied.usage_audit_enabled is True

    def test_explicit_off(self, monkeypatch) -> None:
        monkeypatch.setenv("LANGCHAIN_AGENTX_USAGE_AUDIT", "0")
        cfg = AgentLoopConfig(prompt=PromptConfig(system="x"))
        applied = UsageAuditSwitch.apply(cfg)
        assert applied.usage_audit_enabled is False
