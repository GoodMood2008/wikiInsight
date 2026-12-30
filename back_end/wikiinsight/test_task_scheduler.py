"""
test_task_scheduler.py — 未启动不到点；到点走 TaskRunner；running 跳过；检测失败写 last_error；重启收口。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_runner import TaskRunner
from back_end.wikiinsight.task_scheduler import TaskScheduler
from back_end.wikiinsight.task_start_guard import StartGuardError, TaskStartGuard
from back_end.wikiinsight.task_store import TaskStore


def _create(store: TaskStore, **overrides) -> dict:
    payload = {
        "name": "发布跟踪",
        "urls": ["https://i.zte.com.cn/#/space/" + "a" * 32 + "/wiki/page/" + "b" * 32 + "/view"],
        "prompt": "只写发布",
        "start_at": "2026-12-01T00:00:00+00:00",
        "schedule": {"mode": "interval_minutes", "interval_minutes": 30},
    }
    payload.update(overrides)
    return store.create("u1", payload)


def _ok_guard() -> TaskStartGuard:
    return TaskStartGuard(
        token_service=AsyncMock(get_token=AsyncMock(return_value="tok")),
        model_checker=lambda _uid: None,
    )


class TestTaskScheduler:
    def test_disabled_task_is_not_due(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        scheduler = TaskScheduler(store=store, runner=TaskRunner(store=store, guard=_ok_guard()))
        now = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
        assert scheduler.due_tasks(now) == []
        store.set_schedule_enabled(summary["id"], "10041713", True)
        assert summary["id"] in scheduler.due_tasks(now)

    def test_daily_at_matches_clock(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store, schedule={"mode": "daily_at", "daily_at": "09:00"})
        store.set_schedule_enabled(summary["id"], "10041713", True)
        scheduler = TaskScheduler(store=store, runner=TaskRunner(store=store, guard=_ok_guard()))
        hit = datetime(2026, 12, 30, 9, 0, tzinfo=timezone.utc)
        miss = datetime(2026, 12, 30, 9, 1, tzinfo=timezone.utc)
        assert summary["id"] in scheduler.due_tasks(hit)
        assert scheduler.due_tasks(miss) == []

    @pytest.mark.asyncio
    async def test_tick_starts_enabled_task(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        store.set_schedule_enabled(summary["id"], "10041713", True)
        runner = TaskRunner(store=store, guard=_ok_guard())
        runner.start_background = AsyncMock(return_value={"accepted": True})  # type: ignore[method-assign]
        scheduler = TaskScheduler(store=store, runner=runner)
        now = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
        started = await scheduler.tick(now)
        assert started == [summary["id"]]
        runner.start_background.assert_awaited()
        kwargs = runner.start_background.await_args
        assert kwargs.args[0] == summary["id"]
        assert kwargs.kwargs["require_web_session"] is False
        assert kwargs.kwargs["trigger"] == "schedule"

    @pytest.mark.asyncio
    async def test_running_task_is_skipped(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        store.set_schedule_enabled(summary["id"], "10041713", True)
        state = store.load_state(summary["id"])
        state["status"] = "running"
        state["heartbeat_at"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        store.write_state(summary["id"], state)
        runner = TaskRunner(store=store, guard=_ok_guard())
        runner.start_background = AsyncMock()  # type: ignore[method-assign]
        scheduler = TaskScheduler(store=store, runner=runner)
        started = await scheduler.tick(datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc))
        assert started == []
        runner.start_background.assert_not_called()

    @pytest.mark.asyncio
    async def test_guard_failure_keeps_idle_and_records_error(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        store.set_schedule_enabled(summary["id"], "10041713", True)
        guard = AsyncMock()
        guard.assert_can_start = AsyncMock(side_effect=StartGuardError("没有可用模型", 400))
        runner = TaskRunner(store=store, guard=guard)
        scheduler = TaskScheduler(store=store, runner=runner)
        now = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
        started = await scheduler.tick(now)
        assert started == []
        state = store.load_state(summary["id"])
        assert state["status"] == "idle"
        assert state["last_error"] == "没有可用模型"
        assert list((tmp_path / summary["id"] / "runs").glob("*.yml")) == []
        guard.assert_can_start.reset_mock()
        started_again = await scheduler.tick(now + timedelta(seconds=15))
        assert started_again == []
        guard.assert_can_start.assert_not_called()

    def test_stop_schedule_does_not_require_cancel(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        store.set_schedule_enabled(summary["id"], "10041713", True)
        state = store.load_state(summary["id"])
        state["status"] = "running"
        store.write_state(summary["id"], state)
        store.set_schedule_enabled(summary["id"], "10041713", False)
        assert store.load_task(summary["id"])["schedule_enabled"] is False
        assert store.load_state(summary["id"])["status"] == "running"

    def test_recover_stale_running(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        journal = RunJournal(store)
        run_name = journal.start_run(
            summary["id"],
            trigger="manual",
            run_started_at="2026-12-30T01:00:00+00:00",
            window_start="2026-12-01T00:00:00+00:00",
            window_end="2026-12-30T01:00:00+00:00",
        )
        state = store.load_state(summary["id"])
        stale = (datetime.now(timezone.utc) - timedelta(minutes=10)).replace(microsecond=0).isoformat()
        state["heartbeat_at"] = stale
        store.write_state(summary["id"], state)
        record_path = tmp_path / summary["id"] / "runs" / run_name
        import yaml
        from back_end.tools.file_utils import safe_write_text

        record = yaml.safe_load(record_path.read_text(encoding="utf-8"))
        record["heartbeat_at"] = stale
        safe_write_text(record_path, yaml.safe_dump(record, allow_unicode=True, sort_keys=False))
        runner = TaskRunner(store=store, guard=_ok_guard())
        scheduler = TaskScheduler(store=store, runner=runner, journal=journal)
        scheduler.recover_interrupted_runs()
        recovered = store.load_state(summary["id"])
        assert recovered["status"] == "failed"
        assert recovered["last_run_status"] == "failed"
        assert recovered["window_start"] == "2026-12-01T00:00:00+00:00"
        closed = journal.load_run(summary["id"], run_name)
        assert closed["status"] == "failed"
        assert closed["window_advanced"] is False

    def test_recover_fresh_running_after_restart(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        journal = RunJournal(store)
        run_name = journal.start_run(
            summary["id"],
            trigger="manual",
            run_started_at="2026-12-30T01:00:00+00:00",
            window_start="2026-12-01T00:00:00+00:00",
            window_end="2026-12-30T01:00:00+00:00",
        )
        runner = TaskRunner(store=store, guard=_ok_guard())
        scheduler = TaskScheduler(store=store, runner=runner, journal=journal)
        scheduler.recover_interrupted_runs(require_stale=False)
        recovered = store.load_state(summary["id"])
        assert recovered["status"] == "failed"
        assert recovered["last_error"] == "进程重启后本轮中断"
        assert recovered["window_start"] == "2026-12-01T00:00:00+00:00"
        closed = journal.load_run(summary["id"], run_name)
        assert closed["status"] == "failed"
