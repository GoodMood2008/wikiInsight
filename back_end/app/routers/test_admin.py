from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager


def _make_access_token(userid: str) -> str:
    return JWTManager().create_token(userid, "access")


class TestAdminRouter(unittest.TestCase):
    def setUp(self) -> None:
        from back_end.app.main import app

        self.client = TestClient(app, raise_server_exceptions=False)
        # 保证 admin.db 是干净的
        from back_end.config.settings import WIKI_INSIGHT_PERSISTENCE_DIR

        admin_db_path = os.path.join(WIKI_INSIGHT_PERSISTENCE_DIR, "admin.db")
        if os.path.exists(admin_db_path):
            os.remove(admin_db_path)

    def _mock_auth(self, userid: str = "10041713"):
        return patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value=userid,
        )

    def _auth_cookies(self, userid: str = "10041713") -> dict:
        return {"access_token": _make_access_token(userid)}

    def test_get_my_role_admin(self) -> None:
        """当前用户为默认管理员时，应返回 is_admin=true"""
        with self._mock_auth():
            resp = self.client.get("/wikiinsight/admin/me", cookies=self._auth_cookies())
            assert resp.status_code == 200
            data = resp.json()
            assert data["user_id"] == "10041713"
            assert data["is_admin"] is True

    def test_added_user_is_still_not_admin(self) -> None:
        with self._mock_auth():
            added = self.client.post(
                "/wikiinsight/admin/add",
                json={"user_id": "u1"},
                cookies=self._auth_cookies(),
            )
            assert added.status_code == 200
        with self._mock_auth("u1"):
            resp = self.client.get("/wikiinsight/admin/me", cookies=self._auth_cookies("u1"))
        assert resp.status_code == 200
        assert resp.json()["is_admin"] is False

    def test_admin_crud(self) -> None:
        """管理员可以添加和删除其他管理员"""
        with self._mock_auth():
            cookies = self._auth_cookies()

            r1 = self.client.get("/wikiinsight/admin/list", cookies=cookies)
            assert r1.status_code == 200
            data1 = r1.json()
            assert "10041713" in data1["admin_ids"]

            r2 = self.client.post("/wikiinsight/admin/add", json={"user_id": "u1"}, cookies=cookies)
            assert r2.status_code == 200
            data2 = r2.json()
            assert "u1" in data2["admin_ids"]

            r3 = self.client.request("DELETE", "/wikiinsight/admin/remove", json={"user_id": "10041713"}, cookies=cookies)
            assert r3.status_code == 400

            r4 = self.client.request("DELETE", "/wikiinsight/admin/remove", json={"user_id": "u1"}, cookies=cookies)
            assert r4.status_code == 200
            data4 = r4.json()
            assert "u1" not in data4["admin_ids"]

    def test_non_admin_cannot_access_admin_api(self) -> None:
        """普通用户访问 /list /add /remove 应 403"""
        with self._mock_auth("userX"):
            cookies = self._auth_cookies("userX")
            r1 = self.client.get("/wikiinsight/admin/list", cookies=cookies)
            assert r1.status_code == 403
            r2 = self.client.post("/wikiinsight/admin/add", json={"user_id": "u1"}, cookies=cookies)
            assert r2.status_code == 403
            r3 = self.client.request("DELETE", "/wikiinsight/admin/remove", json={"user_id": "u1"}, cookies=cookies)
            assert r3.status_code == 403


if __name__ == "__main__":
    unittest.main()

