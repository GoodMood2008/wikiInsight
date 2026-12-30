"""
test_home.py — 首页卡片按登录态返回。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager
from back_end.wikiinsight.task_store import TaskStore


def _cookies(userid: str) -> dict:
    return {"access_token": JWTManager().create_token(userid, "access")}


class TestHomeCards:
    def setup_method(self) -> None:
        from back_end.app.main import app

        self.client = TestClient(app)

    def test_anonymous_manual_only(self) -> None:
        resp = self.client.get("/wikiinsight/home/cards")
        assert resp.status_code == 200
        kinds = [item["kind"] for item in resp.json()["items"]]
        assert kinds == ["manual"]

    def test_regular_user_sees_tasks_without_add(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        store.create(
            "10041713",
            {
                "name": "任务A",
                "urls": ["https://i.zte.com.cn/#/space/abc"],
                "start_at": "2026-12-01T00:00:00+00:00",
                "schedule": {"mode": "daily_at", "daily_at": "09:00"},
            },
        )
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="u1",
        ):
            resp = self.client.get("/wikiinsight/home/cards", cookies=_cookies("u1"))
        assert resp.status_code == 200
        kinds = [item["kind"] for item in resp.json()["items"]]
        assert kinds[0] == "manual"
        assert "config" not in kinds
        assert "add" not in kinds
        assert "task" in kinds

    def test_admin_includes_config_and_add(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        with patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value="10041713",
        ):
            resp = self.client.get("/wikiinsight/home/cards", cookies=_cookies("10041713"))
        kinds = [item["kind"] for item in resp.json()["items"]]
        assert kinds[0:2] == ["manual", "config"]
        assert kinds[-1] == "add"
