"""
UsageAuditHost — 挂载 SDK 用量只读路由，仅管理员可访问。
链路位置：main.py → 本类 → /api/usage-audit/*。
当前范围：装配失败只告警，不阻断后端启动。不自建账本。
"""
from __future__ import annotations

import logging

from fastapi import Depends, FastAPI

from back_end.app.auth_user import require_admin

logger = logging.getLogger(__name__)

_AGENT_HOME = ".langchain_agentx"


class UsageAuditHost:
    """宿主只装配 SDK 路由。"""

    def install(self, app: FastAPI) -> None:
        try:
            from langchain_agentx_stream_ui_backend import create_usage_audit_router

            router = create_usage_audit_router(
                workspace_root=None,
                default_homes=[_AGENT_HOME],
            )
        except Exception:  # noqa: BLE001
            logger.exception("usage-audit router setup failed; routes not mounted")
            return
        app.include_router(router, dependencies=[Depends(require_admin)])
