"""
test_icenter_token_service.py — 库内凭据取 token、缓存与重登。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.credential_database import CredentialDatabase
from back_end.wikiinsight.icenter_token_service import ICenterTokenService, TokenLoginError


class TestICenterTokenService:
    @pytest.mark.asyncio
    async def test_login_and_cache(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "c.db"))
        db.save("u1", "pw")
        auth = AsyncMock()
        auth.login = AsyncMock(return_value=(True, "tok-1"))
        svc = ICenterTokenService(credentials=db, auth=auth)
        assert await svc.get_token("u1") == "tok-1"
        assert await svc.get_token("u1") == "tok-1"
        assert auth.login.await_count == 1

    @pytest.mark.asyncio
    async def test_refresh_logs_in_again(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "c.db"))
        db.save("u1", "pw")
        auth = AsyncMock()
        auth.login = AsyncMock(side_effect=[(True, "tok-1"), (True, "tok-2")])
        svc = ICenterTokenService(credentials=db, auth=auth)
        assert await svc.get_token("u1") == "tok-1"
        assert await svc.refresh("u1") == "tok-2"

    @pytest.mark.asyncio
    async def test_missing_credentials(self, tmp_path: Path) -> None:
        db = CredentialDatabase(str(tmp_path / "c.db"))
        auth = AsyncMock()
        svc = ICenterTokenService(credentials=db, auth=auth)
        with pytest.raises(TokenLoginError):
            await svc.get_token("u1")
        auth.login.assert_not_called()
