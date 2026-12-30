"""
test_tasks.py — 任务 CRUD、prompt 回读、PUT 拒绝 start_at、running 409。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from back_end.app.auth.jwt_manager import JWTManager
from back_end.wikiinsight.task_store import TaskStore


def _cookies(userid: str) -> dict:
    return {"access_token": JWTManager().create_token(userid, "access")}


def _body(**overrides):
    data = {
        "name": "发布跟踪",
        "urls": ["https://i.zte.com.cn/#/space/abc"],
        "description": "给人看",
        "prompt": "只写发布变化",
        "start_at": "2026-12-01T00:00:00+00:00",
        "schedule": {"mode": "daily_at", "daily_at": "09:00"},
    }
    data.update(overrides)
    return data


class TestTasksRouter:
    def setup_method(self) -> None:
        from back_end.app.main import app

        self.client = TestClient(app)

    def _auth(self, userid: str = "10041713"):
        return patch(
            "back_end.app.auth_user._auth_svc.verify_token",
            return_value=userid,
        )

    def test_unauthenticated_401(self) -> None:
        resp = self.client.get("/wikiinsight/tasks")
        assert resp.status_code == 401

    def test_create_get_prompt_and_default_disabled(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        with self._auth():
            created = self.client.post(
                "/wikiinsight/tasks",
                json=_body(),
                cookies=_cookies("10041713"),
            )
            assert created.status_code == 200
            task_id = created.json()["id"]
            assert created.json()["schedule_enabled"] is False
            got = self.client.get(
                f"/wikiinsight/tasks/{task_id}",
                cookies=_cookies("10041713"),
            )
        assert got.status_code == 200
        assert got.json()["prompt"] == "只写发布变化"

    def test_legacy_owner_aligned_on_read(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        with self._auth("u2"):
            got = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}",
                cookies=_cookies("u2"),
            )
        assert got.status_code == 200
        assert got.json()["owner_user_id"] == "10041713"

    def test_put_rejects_start_at(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        with self._auth():
            created = self.client.post(
                "/wikiinsight/tasks", json=_body(), cookies=_cookies("10041713")
            )
            task_id = created.json()["id"]
            resp = self.client.put(
                f"/wikiinsight/tasks/{task_id}",
                json={"start_at": "2026-12-02T00:00:00+00:00", "name": "新名称"},
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 400

    def test_running_update_409(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        state = store.load_state(summary["id"])
        state["status"] = "running"
        store.write_state(summary["id"], state)
        with self._auth():
            resp = self.client.put(
                f"/wikiinsight/tasks/{summary['id']}",
                json={"name": "新名称"},
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 409

    def test_other_user_can_read(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("10041713", _body())
        with self._auth("u2"):
            resp = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}",
                cookies=_cookies("u2"),
            )
        assert resp.status_code == 200
        assert resp.json()["name"] == "发布跟踪"

    def test_non_admin_cannot_create(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        with self._auth("u1"):
            resp = self.client.post(
                "/wikiinsight/tasks",
                json=_body(),
                cookies=_cookies("u1"),
            )
        assert resp.status_code == 403

    def test_run_unauthenticated_401(self) -> None:
        resp = self.client.post("/wikiinsight/tasks/abc/run")
        assert resp.status_code == 401

    def test_run_guard_400(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        from back_end.wikiinsight.task_start_guard import StartGuardError

        async def _deny(*_args, **_kwargs):
            raise StartGuardError("没有可用模型，请先在配置管理里配模型", 400)

        with self._auth(), patch(
            "back_end.app.routers.tasks.get_task_runner"
        ) as mock_runner:
            mock_runner.return_value.start_background = _deny
            resp = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/run",
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 400
        assert list((tmp_path / summary["id"] / "runs").glob("*.yml")) == []

    def test_tree_file_status(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        with self._auth("u2"):
            tree = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}/tree",
                cookies=_cookies("u2"),
            )
            file_ok = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}/file",
                params={"path": "task.yml"},
                cookies=_cookies("u2"),
            )
            escaped = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}/file",
                params={"path": "../secret.txt"},
                cookies=_cookies("u2"),
            )
            status = self.client.get(
                f"/wikiinsight/tasks/{summary['id']}/status",
                cookies=_cookies("u2"),
            )
        assert tree.status_code == 200
        assert file_ok.status_code == 200
        assert "只写发布变化" in file_ok.json()["content"]
        assert escaped.status_code == 400
        assert status.status_code == 200
        assert status.json()["status"] == "idle"
        assert "history" not in status.json()

    def test_schedule_start_guard_keeps_disabled(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        from back_end.wikiinsight.task_start_guard import StartGuardError

        async def _deny(*_args, **_kwargs):
            raise StartGuardError("没有可用模型，请先在配置管理里配模型", 400)

        with self._auth(), patch(
            "back_end.app.routers.tasks.TaskStartGuard.assert_can_start",
            new=_deny,
        ):
            resp = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/schedule/start",
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 400
        assert store.load_task(summary["id"])["schedule_enabled"] is False

    def test_stop_without_running_409(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _body())
        with self._auth():
            resp = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/stop",
                cookies=_cookies("10041713"),
            )
        assert resp.status_code == 409

    def test_non_admin_cannot_write_or_run(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.setenv("WIKI_INSIGHT_TASKS_ROOT", str(tmp_path))
        store = TaskStore(str(tmp_path))
        summary = store.create("10041713", _body())
        with self._auth("u1"):
            cookies = _cookies("u1")
            created = self.client.post(
                "/wikiinsight/tasks", json=_body(name="另一任务"), cookies=cookies
            )
            updated = self.client.put(
                f"/wikiinsight/tasks/{summary['id']}",
                json={"name": "新名称"},
                cookies=cookies,
            )
            deleted = self.client.delete(
                f"/wikiinsight/tasks/{summary['id']}", cookies=cookies
            )
            ran = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/run", cookies=cookies
            )
            stopped = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/stop", cookies=cookies
            )
            scheduled = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/schedule/start", cookies=cookies
            )
            unscheduled = self.client.post(
                f"/wikiinsight/tasks/{summary['id']}/schedule/stop", cookies=cookies
            )
        assert created.status_code == 403
        assert updated.status_code == 403
        assert deleted.status_code == 403
        assert ran.status_code == 403
        assert stopped.status_code == 403
        assert scheduled.status_code == 403
        assert unscheduled.status_code == 403
        assert updated.json()["detail"] == "只有管理员可以执行此操作"
