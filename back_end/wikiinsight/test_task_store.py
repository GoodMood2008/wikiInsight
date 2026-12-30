"""
test_task_store.py — 建任务目录、默认未启动、PUT 不改 start_at、running 冲突。
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from back_end.wikiinsight.task_store import (
    TaskConflictError,
    TaskPermissionError,
    TaskStore,
    TaskStoreError,
)


def _payload(**overrides):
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


class TestTaskStore:
    def test_create_writes_task_and_state(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        task_dir = tmp_path / summary["id"]
        assert (task_dir / "task.yml").is_file()
        assert (task_dir / "state.yml").is_file()
        for name in ("runs", "raw", "wiki", "reports"):
            assert (task_dir / name).is_dir()
        task = yaml.safe_load((task_dir / "task.yml").read_text(encoding="utf-8"))
        state = yaml.safe_load((task_dir / "state.yml").read_text(encoding="utf-8"))
        assert task["schedule_enabled"] is False
        assert task["prompt"] == "只写发布变化"
        assert state["window_start"] == task["start_at"]
        assert state["status"] == "idle"

    def test_update_rejects_start_at(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        with pytest.raises(TaskStoreError):
            store.update(summary["id"], "10041713", {"start_at": "2026-12-02T00:00:00+00:00"})

    def test_update_prompt(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        updated = store.update(summary["id"], "10041713", {"prompt": "新口径"})
        assert updated["prompt"] == "新口径"

    def test_running_blocks_update_and_delete(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        state = store.load_state(summary["id"])
        state["status"] = "running"
        store.write_state(summary["id"], state)
        with pytest.raises(TaskConflictError):
            store.update(summary["id"], "10041713", {"name": "新名称"})
        with pytest.raises(TaskConflictError):
            store.delete(summary["id"], "10041713")

    def test_list_only_owner_tasks(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        store.create("u1", _payload(name="A"))
        store.create("u2", _payload(name="B"))
        names = [item["name"] for item in store.list_for_user("u1")]
        assert names == ["A"]

    def test_list_all_summaries_includes_every_task(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        store.create("10041713", _payload(name="A"))
        store.create("u2", _payload(name="B"))
        names = sorted(item["name"] for item in store.list_all_summaries())
        assert names == ["A", "B"]

    def test_any_logged_in_user_can_read(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("10041713", _payload())
        got = store.get_summary(summary["id"], "u2")
        assert got["name"] == "发布跟踪"

    def test_non_admin_cannot_write(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("10041713", _payload())
        with pytest.raises(TaskPermissionError):
            store.update(summary["id"], "u2", {"prompt": "改"})
        with pytest.raises(TaskPermissionError):
            store.delete(summary["id"], "u2")
        with pytest.raises(TaskPermissionError):
            store.set_schedule_enabled(summary["id"], "u2", True)

    def test_align_legacy_owner_to_admin(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        raw = yaml.safe_load((tmp_path / summary["id"] / "task.yml").read_text(encoding="utf-8"))
        assert raw["owner_user_id"] == "u1"
        aligned = TaskStore(str(tmp_path))
        assert aligned.load_task(summary["id"])["owner_user_id"] == "10041713"
