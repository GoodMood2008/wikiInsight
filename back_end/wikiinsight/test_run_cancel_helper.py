"""
test_run_cancel_helper.py — 未运行 409；停止后 canceled，窗口不推进，锁释放。
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.run_cancel_helper import RunCancelHelper
from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_runner import TaskRunner
from back_end.wikiinsight.task_start_guard import TaskStartGuard
from back_end.wikiinsight.task_store import TaskConflictError, TaskStore
from back_end.wikiinsight.theme_keeper import HeuristicThemeRunner, ThemeKeeper
from back_end.wikiinsight.wiki_compiler import WikiCompiler


class _SlowClient:
    async def get_page(self, space_id: str, page_id: str) -> dict:
        await asyncio.sleep(30)
        return {
            "title": "根页",
            "update_date": "2026-12-15T00:00:00+00:00",
            "parent_page_id": "",
            "markdown": "页面正文",
        }

    async def list_children(self, space_id: str, page_id: str) -> list:
        return []

    async def aclose(self) -> None:
        return None


class _FakeRunner:
    async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
        wiki = Path(task_dir) / "wiki"
        wiki.mkdir(parents=True, exist_ok=True)
        (wiki / "index.md").write_text("# Knowledge Base Index\n", encoding="utf-8")
        log = wiki / "log.md"
        previous = log.read_text(encoding="utf-8") if log.is_file() else "# Wiki Log\n"
        log.write_text(previous + f"- {rel_path}\n", encoding="utf-8")


def _create(store: TaskStore) -> dict:
    space = "a" * 32
    root = "b" * 32
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": [f"https://i.zte.com.cn/#/space/{space}/wiki/page/{root}/view"],
            "prompt": "只写发布",
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


def _runner(store: TaskStore) -> TaskRunner:
    journal = RunJournal(store)
    return TaskRunner(
        store=store,
        guard=TaskStartGuard(
            token_service=AsyncMock(get_token=AsyncMock(return_value="tok")),
            model_checker=lambda _uid: None,
        ),
        journal=journal,
        compiler=WikiCompiler(journal, runner=_FakeRunner()),
        theme_keeper=ThemeKeeper(store, runner=HeuristicThemeRunner()),
        client_factory=lambda _owner: _SlowClient(),
    )


class TestRunCancelHelper:
    @pytest.mark.asyncio
    async def test_stop_without_running_conflicts(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        helper = RunCancelHelper(store, runner=_runner(store))
        with pytest.raises(TaskConflictError):
            await helper.stop(summary["id"], "u1")

    @pytest.mark.asyncio
    async def test_stop_marks_canceled_and_keeps_window(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store)
        await runner.start_background(summary["id"], "u1", "manual", True)
        await asyncio.sleep(0.05)
        helper = RunCancelHelper(store, runner=runner)
        result = await helper.stop(summary["id"], "u1")
        assert result["status"] == "canceled"
        state = store.load_state(summary["id"])
        assert state["status"] == "canceled"
        assert state["last_run_status"] == "canceled"
        assert state["window_start"] == "2026-12-01T00:00:00+00:00"
        assert runner.is_running(summary["id"]) is False
