"""
ICenterTokenService — 用库内凭据 MCP 登录取 token，内存缓存。
链路位置：TaskStartGuard / ICenterPageClient → 本类 → CredentialDatabase + AuthService.login。
当前范围：取 token、过期后重登。不把 token 或密码写入任务目录。
"""
from __future__ import annotations

import logging
from typing import Dict, Optional, Tuple

from back_end.app.auth.auth_service import AuthService
from back_end.wikiinsight.credential_database import (
    CredentialDatabase,
    get_credential_database,
)

logger = logging.getLogger(__name__)


class TokenLoginError(RuntimeError):
    """库内凭据无法登录取 token。"""


class ICenterTokenService:
    """同一所有者的多个任务共用未过期 token。"""

    def __init__(
        self,
        credentials: Optional[CredentialDatabase] = None,
        auth: Optional[AuthService] = None,
    ) -> None:
        self._credentials = credentials or get_credential_database()
        self._auth = auth or AuthService()
        self._cache: Dict[str, str] = {}

    async def get_token(self, user_id: str, force_refresh: bool = False) -> str:
        uid = (user_id or "").strip()
        if not uid:
            raise TokenLoginError("缺少用户")
        if not force_refresh and uid in self._cache:
            return self._cache[uid]
        token = await self._login(uid)
        self._cache[uid] = token
        return token

    async def refresh(self, user_id: str) -> str:
        return await self.get_token(user_id, force_refresh=True)

    def invalidate(self, user_id: str) -> None:
        self._cache.pop((user_id or "").strip(), None)

    async def _login(self, user_id: str) -> str:
        password = self._credentials.load_password(user_id)
        if not password:
            raise TokenLoginError("没有库内下载凭据，请重新登录")
        ok, result = await self._auth.login(user_id, password)
        if not ok or not result:
            raise TokenLoginError("库内凭据无法登录，请重新登录")
        logger.info("ICenterTokenService login ok userid=%s", user_id)
        return str(result)


_SERVICE: Optional[ICenterTokenService] = None


def get_token_service() -> ICenterTokenService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = ICenterTokenService()
    return _SERVICE


def reset_token_service() -> None:
    global _SERVICE
    _SERVICE = None
