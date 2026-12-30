"""
test_admin_config.py — 登录后唯一管理员是 10041713。
"""
from __future__ import annotations

from back_end.config.admin_config import DEFAULT_ADMIN_ID, AdminConfig


class TestAdminConfig:
    def test_only_default_id_is_admin(self) -> None:
        assert AdminConfig.is_admin(DEFAULT_ADMIN_ID) is True
        assert AdminConfig.is_admin(" 10041713 ") is True
        assert AdminConfig.is_admin("u1") is False
        assert AdminConfig.is_admin("") is False
        assert AdminConfig.is_admin(None) is False
