"""
TaskStartGuard — 启动前检测网页会话、库内登录与可用模型。
链路位置：立即运行 / 启动定时 / 调度到点 → 本类。失败不进入 running。
当前范围：三道检测。workflow 不经过本类取 token。
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from back_end.model.chat_llm_config_manager import get_chat_llm_config_manager
from back_end.wikiinsight.icenter_token_service import (
    ICenterTokenService,
    TokenLoginError,
    get_token_service,
)


class StartGuardError(RuntimeError):
    """启动被拒绝。status_code 给路由映射。"""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class TaskStartGuard:
    """手动启动要求网页会话；一律检查所有者凭据与模型。"""

    def __init__(
        self,
        token_service: Optional[ICenterTokenService] = None,
        model_checker=None,
    ) -> None:
        self._tokens = token_service or get_token_service()
        self._model_checker = model_checker or self._default_model_check

    async def assert_can_start(
        self,
        task: Dict[str, Any],
        actor_user_id: Optional[str],
        require_web_session: bool,
    ) -> None:
        if require_web_session and not actor_user_id:
            raise StartGuardError("未登录", status_code=401)
        owner = str(task.get("owner_user_id") or "").strip()
        if not owner:
            raise StartGuardError("任务缺少所有者")
        try:
            await self._tokens.get_token(owner)
        except TokenLoginError as exc:
            raise StartGuardError(str(exc) or "登录不了，请重新登录") from exc
        try:
            self._model_checker(owner)
        except ValueError as exc:
            raise StartGuardError(str(exc) or "没有可用模型，请先在配置管理里配模型") from exc

    def _default_model_check(self, owner_user_id: str) -> None:
        get_chat_llm_config_manager().list_user_models(owner_user_id)
