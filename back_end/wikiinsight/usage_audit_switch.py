"""
UsageAuditSwitch — 给内层 AgentLoopConfig 打开用量审计。
链路位置：InsightLoopLoader → 本类 → AgentLoopConfig.usage_audit_enabled。
当前范围：缺省开；LANGCHAIN_AGENTX_USAGE_AUDIT=0 关闭。不改任务终态。
"""
from __future__ import annotations

import dataclasses
import os

from langchain_agentx.loop.config.loop_config import AgentLoopConfig

_ENV_KEY = "LANGCHAIN_AGENTX_USAGE_AUDIT"
_OFF_VALUE = "0"


class UsageAuditSwitch:
    """用量审计开关：取值与注入集中在此。"""

    @staticmethod
    def enabled() -> bool:
        return os.environ.get(_ENV_KEY, "1").strip() != _OFF_VALUE

    @classmethod
    def apply(cls, config: AgentLoopConfig) -> AgentLoopConfig:
        return dataclasses.replace(config, usage_audit_enabled=cls.enabled())
