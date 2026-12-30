"""
本地 LLM 配置路由单元测试（sqlite 落库）。

通过环境变量 WIKI_INSIGHT_LLM_DB_PATH 指向临时文件，绝不删除正式 llm_config.db。
"""
from __future__ import annotations

import os
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager


def _make_access_token(userid: str = "10041713") -> str:
    """生成有效的 access_token 用于测试。"""
    return JWTManager().create_token(userid, "access")


class TestLlmConfigRouter(unittest.TestCase):
    """本地 LLM 配置路由测试"""

    def setUp(self):
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self._llm_test_db = path
        self._env = patch.dict(os.environ, {"WIKI_INSIGHT_LLM_DB_PATH": path})
        self._env.start()
        self.addCleanup(self._tear_down_llm_env)

        from back_end.app.main import app

        self.client = TestClient(app, raise_server_exceptions=False)
        self.token = _make_access_token("10041713")

    def _auth_cookies(self) -> dict:
        return {"access_token": self.token}

    def _mock_auth(self):
        return patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="10041713",
        )

    def _tear_down_llm_env(self) -> None:
        try:
            self._env.stop()
        finally:
            p = getattr(self, "_llm_test_db", None)
            if p and os.path.exists(p):
                os.remove(p)

    def test_user_models_success(self):
        """正常用例：获取用户模型列表"""
        with self._mock_auth():
            response = self.client.get("/api/llm-config/user-models", cookies=self._auth_cookies())
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["user_id"], "10041713")
            self.assertEqual(data["default_model_name_alpha"], "")
            self.assertEqual(data["model_config_list"], [])
            self.assertEqual(data.get("need_create"), True)

    def test_user_models_unauthorized(self):
        """异常用例：未授权访问"""
        response = self.client.get("/api/llm-config/user-models")
        self.assertEqual(response.status_code, 401)

    def test_user_models_non_admin_403(self):
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="u1",
        ):
            response = self.client.get(
                "/api/llm-config/user-models",
                cookies={"access_token": _make_access_token("u1")},
            )
        self.assertEqual(response.status_code, 403)

    def test_llm_config_writes_non_admin_403(self):
        cookies = {"access_token": _make_access_token("u1")}
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="u1",
        ):
            created = self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Model 1",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=cookies,
            )
            updated = self.client.put(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Model 1",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=cookies,
            )
            deleted = self.client.request(
                "DELETE",
                "/api/llm-config/model-config",
                json={"model_name_alpha": "m1"},
                cookies=cookies,
            )
            defaulted = self.client.post(
                "/api/llm-config/default-model",
                json={"model_name_alpha": "m1"},
                cookies=cookies,
            )
            tested = self.client.post(
                "/api/llm-config/test-model",
                json={"model_name_alpha": "m1", "timeout": 1},
                cookies=cookies,
            )
        self.assertEqual(created.status_code, 403)
        self.assertEqual(updated.status_code, 403)
        self.assertEqual(deleted.status_code, 403)
        self.assertEqual(defaulted.status_code, 403)
        self.assertEqual(tested.status_code, 403)

    def test_set_default_model_success(self):
        """正常用例：设置默认模型"""
        with self._mock_auth():
            res_create = self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Model 1",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            self.assertEqual(res_create.status_code, 200)

            res_default = self.client.post(
                "/api/llm-config/default-model",
                json={"model_name_alpha": "m1"},
                cookies=self._auth_cookies(),
            )
            self.assertEqual(res_default.status_code, 200)

    def test_create_model_config_success(self):
        """正常用例：创建模型配置"""
        with self._mock_auth():
            response = self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "test-model",
                    "model_name": "Test Model",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            self.assertEqual(response.status_code, 200)

            response2 = self.client.get("/api/llm-config/user-models", cookies=self._auth_cookies())
            self.assertEqual(response2.status_code, 200)
            data = response2.json()
            self.assertEqual(data["default_model_name_alpha"], "test-model")
            item = data["model_config_list"][0]
            self.assertTrue(item["thinking_enabled"])

    def test_thinking_enabled_roundtrip_and_put_keep(self):
        """创建默认开；显式关；PUT 缺字段不重置。"""
        with self._mock_auth():
            self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m-think",
                    "model_name": "Think Model",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                    "thinking_enabled": False,
                },
                cookies=self._auth_cookies(),
            )
            listed = self.client.get(
                "/api/llm-config/user-models", cookies=self._auth_cookies()
            ).json()
            item = next(
                x for x in listed["model_config_list"]
                if x["model_name_alpha"] == "m-think"
            )
            self.assertFalse(item["thinking_enabled"])

            # PUT 不带 thinking_enabled → 保持 False
            put = self.client.put(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m-think",
                    "model_name": "Think Model 2",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test2",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            self.assertEqual(put.status_code, 200)
            listed2 = self.client.get(
                "/api/llm-config/user-models", cookies=self._auth_cookies()
            ).json()
            item2 = next(
                x for x in listed2["model_config_list"]
                if x["model_name_alpha"] == "m-think"
            )
            self.assertEqual(item2["model_name"], "Think Model 2")
            self.assertFalse(item2["thinking_enabled"])

    def test_test_model_calls_local_chat_llm(self):
        """test-model：应调用 back_end/model/chat_llm.py 的 test_chat_llm。"""
        import sys
        import types

        fake_chat_llm = types.ModuleType("back_end.model.chat_llm")
        fake_chat_llm.test_chat_llm = lambda *args, **kwargs: (True, "ok")

        with patch.dict(sys.modules, {"back_end.model.chat_llm": fake_chat_llm}), self._mock_auth():
            response = self.client.post(
                "/api/llm-config/test-model",
                json={"model_name_alpha": "m1", "timeout": 1},
                cookies=self._auth_cookies(),
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["success"], True)
            self.assertEqual(response.json()["detail"], "ok")

    def test_update_model_config_success(self):
        """正常用例：更新模型配置"""
        with self._mock_auth():
            self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Model 1",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            response = self.client.put(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Updated Model",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk2",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            self.assertEqual(response.status_code, 200)

    def test_delete_model_config_success(self):
        """正常用例：删除模型配置"""
        with self._mock_auth():
            self.client.post(
                "/api/llm-config/model-config",
                json={
                    "model_name_alpha": "m1",
                    "model_name": "Model 1",
                    "base_url": "https://api.example.com",
                    "open_api_key": "sk-test",
                    "scope": "private",
                },
                cookies=self._auth_cookies(),
            )
            response = self.client.request(
                "DELETE",
                "/api/llm-config/model-config",
                json={"model_name_alpha": "m1"},
                cookies=self._auth_cookies(),
            )
            self.assertEqual(response.status_code, 200)

    def test_create_model_missing_fields(self):
        """边界用例：缺少必填字段"""
        with self._mock_auth():
            response = self.client.post(
                "/api/llm-config/model-config",
                json={"model_name_alpha": "test"},
                cookies=self._auth_cookies(),
            )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
