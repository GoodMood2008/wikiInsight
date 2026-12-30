"""
test_task_start_guard.py — 未登录、凭据失败、无模型均拒绝启动。
"""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.icenter_token_service import TokenLoginError
from back_end.wikiinsight.task_start_guard import StartGuardError, TaskStartGuard


def _task() -> dict:
    return {"id": "t1", "owner_user_id": "owner1"}


class TestTaskStartGuard:
    @pytest.mark.asyncio
    async def test_manual_requires_session(self) -> None:
        tokens = AsyncMock()
        guard = TaskStartGuard(token_service=tokens, model_checker=lambda _uid: None)
        with pytest.raises(StartGuardError) as ei:
            await guard.assert_can_start(_task(), None, require_web_session=True)
        assert ei.value.status_code == 401
        tokens.get_token.assert_not_called()

    @pytest.mark.asyncio
    async def test_credential_login_failure(self) -> None:
        tokens = AsyncMock()
        tokens.get_token = AsyncMock(side_effect=TokenLoginError("库内凭据无法登录，请重新登录"))
        guard = TaskStartGuard(token_service=tokens, model_checker=lambda _uid: None)
        with pytest.raises(StartGuardError) as ei:
            await guard.assert_can_start(_task(), "owner1", require_web_session=True)
        assert ei.value.status_code == 400
        assert "登录" in ei.value.message

    @pytest.mark.asyncio
    async def test_missing_model(self) -> None:
        tokens = AsyncMock()
        tokens.get_token = AsyncMock(return_value="tok")

        def _no_model(_uid: str) -> None:
            raise ValueError("当前用户没有任何可用模型配置，请先创建模型")

        guard = TaskStartGuard(token_service=tokens, model_checker=_no_model)
        with pytest.raises(StartGuardError) as ei:
            await guard.assert_can_start(_task(), "owner1", require_web_session=True)
        assert ei.value.status_code == 400
        assert "模型" in ei.value.message

    @pytest.mark.asyncio
    async def test_success(self) -> None:
        tokens = AsyncMock()
        tokens.get_token = AsyncMock(return_value="tok")
        guard = TaskStartGuard(token_service=tokens, model_checker=lambda _uid: None)
        await guard.assert_can_start(_task(), "owner1", require_web_session=True)
        tokens.get_token.assert_awaited_once_with("owner1")

    @pytest.mark.asyncio
    async def test_schedule_does_not_need_web_session(self) -> None:
        tokens = AsyncMock()
        tokens.get_token = AsyncMock(return_value="tok")
        guard = TaskStartGuard(token_service=tokens, model_checker=lambda _uid: None)
        await guard.assert_can_start(_task(), None, require_web_session=False)
