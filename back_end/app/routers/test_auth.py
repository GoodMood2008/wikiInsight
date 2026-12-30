"""
本地认证路由单元测试 — 直接挂载 auth router，不依赖 main.py。
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager
from back_end.app.routers.auth import router as auth_router
from back_end.wikiinsight.credential_database import (
    CredentialDatabase,
    reset_credential_database,
)


def _make_access_token(userid: str = "testuser") -> str:
    """生成有效的 access_token 用于测试。"""
    return JWTManager().create_token(userid, "access")


def _create_test_app() -> TestClient:
    """创建仅挂载 auth 路由的测试 app。"""
    app = FastAPI()
    app.include_router(auth_router)
    return TestClient(app)


class TestAuthLogin(unittest.TestCase):

    def test_login_success(self):
        """正常用例：登录成功，返回 userid + Set-Cookie"""
        client = _create_test_app()
        with patch(
            "back_end.app.routers.auth.auth_svc.login",
            new_callable=AsyncMock,
            return_value=(True, "token-xxx"),
        ), patch(
            "back_end.app.routers.auth.get_credential_database"
        ) as mock_db_fn:
            mock_db = MagicMock()
            mock_db_fn.return_value = mock_db
            resp = client.post(
                "/api/auth/login",
                json={"userid": "testuser", "password": "pass123"},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.json()["userid"], "testuser")
            self.assertIn("access_token", resp.cookies)
            mock_db.save.assert_called_once_with("testuser", "pass123")

    def test_login_failure(self):
        """异常用例：凭证错误返回 401"""
        client = _create_test_app()
        with patch(
            "back_end.app.routers.auth.auth_svc.login",
            new_callable=AsyncMock,
            return_value=(False, "Invalid credentials"),
        ), patch(
            "back_end.app.routers.auth.get_credential_database"
        ) as mock_db_fn:
            resp = client.post(
                "/api/auth/login",
                json={"userid": "testuser", "password": "wrong"},
            )
            self.assertEqual(resp.status_code, 401)
            mock_db_fn.return_value.save.assert_not_called()

    def test_login_empty_body(self):
        """边界用例：空请求体返回 422"""
        client = _create_test_app()
        resp = client.post("/api/auth/login", json={})
        self.assertEqual(resp.status_code, 422)

    def test_login_saves_encrypted_cred_to_database(self):
        """登录成功后密码加密写入 CredentialDatabase。"""
        client = _create_test_app()
        with patch(
            "back_end.app.routers.auth.auth_svc.login",
            new_callable=AsyncMock,
            return_value=(True, "token-xxx"),
        ):
            with tempfile.TemporaryDirectory() as td:
                db_path = str(Path(td) / "credentials.db")
                with patch.dict("os.environ", {"WIKI_INSIGHT_CRED_DB_PATH": db_path}):
                    reset_credential_database()
                    resp = client.post(
                        "/api/auth/login",
                        json={"userid": "creduser", "password": "secret-xyz"},
                    )
                    self.assertEqual(resp.status_code, 200)
                    db = CredentialDatabase(db_path)
                    self.assertEqual(db.load_password("creduser"), "secret-xyz")
                    reset_credential_database()


class TestAuthLogout(unittest.TestCase):

    def test_logout(self):
        """正常用例：logout 返回 success"""
        client = _create_test_app()
        resp = client.post("/api/auth/logout")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["success"])

    def test_logout_keeps_download_credentials(self):
        """退出登录只清 Cookie，库内下载凭据保留。"""
        client = _create_test_app()
        token = _make_access_token("outuser")
        with tempfile.TemporaryDirectory() as td:
            db_path = str(Path(td) / "credentials.db")
            with patch.dict("os.environ", {"WIKI_INSIGHT_CRED_DB_PATH": db_path}):
                reset_credential_database()
                CredentialDatabase(db_path).save("outuser", "keep-me")
                resp = client.post(
                    "/api/auth/logout",
                    cookies={"access_token": token},
                )
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(
                    CredentialDatabase(db_path).load_password("outuser"),
                    "keep-me",
                )
                reset_credential_database()


class TestAuthCheck(unittest.TestCase):

    def test_check_authenticated(self):
        """正常用例：有效 Cookie 返回 ok:true + authenticated:true"""
        client = _create_test_app()
        token = _make_access_token("testuser")
        resp = client.get("/api/auth/check", cookies={"access_token": token})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["authenticated"])
        self.assertEqual(body["userid"], "testuser")

    def test_check_not_authenticated_no_cookie(self):
        """异常用例：无 Cookie 返回 ok:false（非 401）"""
        client = _create_test_app()
        resp = client.get("/api/auth/check")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertFalse(body["authenticated"])

    def test_check_invalid_token(self):
        """异常用例：无效 token 返回 ok:false"""
        client = _create_test_app()
        resp = client.get(
            "/api/auth/check",
            cookies={"access_token": "invalid.token.value"},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertFalse(body["ok"])
        self.assertFalse(body["authenticated"])


class TestAuthMe(unittest.TestCase):

    def test_me_authenticated(self):
        """正常用例：有效 Cookie 返回 userid"""
        client = _create_test_app()
        token = _make_access_token("testuser")
        resp = client.get("/api/auth/me", cookies={"access_token": token})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["userid"], "testuser")

    def test_me_not_authenticated(self):
        """异常用例：无 Cookie 返回 401"""
        client = _create_test_app()
        resp = client.get("/api/auth/me")
        self.assertEqual(resp.status_code, 401)

    def test_me_invalid_token(self):
        """异常用例：无效 token 返回 401"""
        client = _create_test_app()
        resp = client.get(
            "/api/auth/me",
            cookies={"access_token": "invalid.token.value"},
        )
        self.assertEqual(resp.status_code, 401)


if __name__ == "__main__":
    unittest.main()
