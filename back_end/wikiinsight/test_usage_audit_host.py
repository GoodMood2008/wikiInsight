"""
test_usage_audit_host.py — 未登录 401，普通用户 403，管理员可访问。
"""
from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager


def _cookies(userid: str) -> dict:
    return {"access_token": JWTManager().create_token(userid, "access")}


class TestUsageAuditHost:
    def setup_method(self) -> None:
        from back_end.app.main import app

        self.client = TestClient(app, raise_server_exceptions=False)

    def test_unauthenticated_401(self) -> None:
        resp = self.client.get("/api/usage-audit/graph-products")
        assert resp.status_code == 401

    def test_normal_user_403(self) -> None:
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="normal-user",
        ), patch(
            "back_end.config.admin_config.AdminConfig.is_admin",
            return_value=False,
        ):
            resp = self.client.get(
                "/api/usage-audit/graph-products",
                cookies=_cookies("normal-user"),
            )
        assert resp.status_code == 403

    def test_admin_can_query(self) -> None:
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="10041713",
        ):
            resp = self.client.get(
                "/api/usage-audit/graph-products",
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 200
