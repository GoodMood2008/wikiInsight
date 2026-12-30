"""
test_task_browser.py — 目录树、路径越界、当前看板字段。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from back_end.wikiinsight.task_browser import TaskBrowser, TaskBrowserError
from back_end.wikiinsight.task_store import TaskStore


def _create(store: TaskStore) -> dict:
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": ["https://i.zte.com.cn/#/space/abc"],
            "prompt": "只写发布变化",
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


class TestTaskBrowser:
    def test_tree_and_read_task_yml(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        browser = TaskBrowser(store)
        tree = browser.tree(summary["id"], "u1")
        names = [node["name"] for node in tree["nodes"]]
        assert names == ["task.yml", "state.yml", "runs", "raw", "wiki", "reports"]
        content = browser.read_file(summary["id"], "u1", "task.yml")["content"]
        assert "只写发布变化" in content

    def test_rejects_path_escape(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        browser = TaskBrowser(store)
        with pytest.raises(TaskBrowserError):
            browser.read_file(summary["id"], "u1", "../secret.txt")

    def test_status_is_current_dashboard_only(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        status = TaskBrowser(store).status(summary["id"], "u1")
        assert status["status"] == "idle"
        assert status["schedule_enabled"] is False
        assert "phase" in status
        assert "heartbeat_at" in status
        assert "heartbeat_stale" in status
        assert "progress" in status
        assert "last_run_path" in status
        assert "runs" not in status
        assert "history" not in status
