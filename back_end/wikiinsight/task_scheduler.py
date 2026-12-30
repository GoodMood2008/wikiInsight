"""
TaskScheduler — FastAPI 进程内到点叫醒已启动定时的任务。
链路位置：应用 lifespan → 本类 → TaskRunner.start_background。
当前范围：daily_at 与 interval_minutes；只处理 schedule_enabled。不改任务配置，不把定时器放进 agent loop。
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Callable, Dict, Optional

from back_end.wikiinsight.insight_constants import HEARTBEAT_STALE_SEC
from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_runner import TaskRunner, get_task_runner
from back_end.wikiinsight.task_start_guard import StartGuardError
from back_end.wikiinsight.task_store import TaskConflictError, TaskStore
from back_end.wikiinsight.window_clock import WindowClock, WindowClockError

logger = logging.getLogger(__name__)

TICK_SECONDS = 15


class TaskScheduler:
    """到点与立即运行走同一条 TaskRunner。"""

    def __init__(
        self,
        store: Optional[TaskStore] = None,
        runner: Optional[TaskRunner] = None,
        journal: Optional[RunJournal] = None,
        clock: Optional[WindowClock] = None,
        now_fn: Optional[Callable[[], datetime]] = None,
        tick_seconds: int = TICK_SECONDS,
    ) -> None:
        self._store = store or TaskStore()
        self._runner = runner
        self._journal = journal or RunJournal(self._store)
        self._clock = clock or WindowClock()
        self._now_fn = now_fn or (lambda: datetime.now().astimezone())
        self._tick_seconds = tick_seconds
        self._task: Optional[asyncio.Task] = None
        self._fired_daily: Dict[str, str] = {}
        self._guard_blocked_until: Dict[str, datetime] = {}
        self._stopped = asyncio.Event()

    def _runner_or_default(self) -> TaskRunner:
        return self._runner or get_task_runner()

    def recover_interrupted_runs(self, *, require_stale: bool = False) -> None:
        """无进程内锁的 running 收口为 failed，窗口不推进。

        进程刚启动时上一轮执行已经不在，心跳是否仍新都应收口。
        运行中只收口心跳超时且无锁的轮次。
        """
        runner = self._runner_or_default()
        now = datetime.now(timezone.utc)
        locks = getattr(runner, "_locks", set())
        for task_id in self._store.list_all_ids():
            if task_id in locks:
                continue
            try:
                state = self._store.load_state(task_id)
            except Exception:
                continue
            if str(state.get("status") or "") != "running":
                continue
            stale = True
            heartbeat = state.get("heartbeat_at")
            if heartbeat:
                try:
                    beat = self._clock.parse(str(heartbeat))
                    stale = (now - beat).total_seconds() > HEARTBEAT_STALE_SEC
                except WindowClockError:
                    stale = True
            if require_stale and not stale:
                continue
            reason = (
                "进程重启后本轮中断"
                if not require_stale
                else "心跳超时，本轮中断"
            )
            run_path = str(state.get("last_run_path") or "")
            run_name = run_path.split("/", 1)[-1] if run_path else ""
            if run_name:
                try:
                    self._journal.close_run(
                        task_id,
                        run_name,
                        status="failed",
                        dashboard_status="failed",
                        last_run_status="failed",
                        last_error=reason,
                        window_advanced=False,
                    )
                    continue
                except Exception:
                    logger.exception("recover close_run failed task_id=%s", task_id)
            state["status"] = "failed"
            state["last_run_status"] = "failed"
            state["last_error"] = reason
            state["phase"] = None
            self._store.write_state(task_id, state)

    def due_tasks(self, now: Optional[datetime] = None) -> list[str]:
        moment = now or self._now_fn()
        due: list[str] = []
        runner = self._runner_or_default()
        for task_id in self._store.list_all_ids():
            try:
                task = self._store.load_task(task_id)
                state = self._store.load_state(task_id)
            except Exception:
                continue
            if not bool(task.get("schedule_enabled")):
                continue
            if runner.is_running(task_id):
                continue
            if self._is_due(task_id, task, state, moment):
                due.append(task_id)
        return due

    async def tick(self, now: Optional[datetime] = None) -> list[str]:
        started: list[str] = []
        moment = now or self._now_fn()
        self.recover_interrupted_runs(require_stale=True)
        runner = self._runner_or_default()
        for task_id in self.due_tasks(moment):
            task = self._store.load_task(task_id)
            try:
                await runner.start_background(
                    task_id,
                    None,
                    trigger="schedule",
                    require_web_session=False,
                )
                started.append(task_id)
                self._mark_daily_fired(task_id, task, moment)
                self._guard_blocked_until.pop(task_id, None)
            except StartGuardError as exc:
                state = self._store.load_state(task_id)
                state["last_error"] = exc.message
                self._store.write_state(task_id, state)
                self._backoff_guard_failure(task_id, task, moment)
                logger.warning("schedule guard failed task_id=%s: %s", task_id, exc.message)
            except TaskConflictError:
                logger.info("schedule skip running task_id=%s", task_id)
            except Exception:
                logger.exception("schedule start failed task_id=%s", task_id)
        return started

    async def start(self) -> None:
        if self._task is not None:
            return
        self._stopped.clear()
        self.recover_interrupted_runs(require_stale=False)
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stopped.set()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def _loop(self) -> None:
        try:
            while not self._stopped.is_set():
                try:
                    await self.tick()
                except Exception:
                    logger.exception("scheduler tick failed")
                try:
                    await asyncio.wait_for(self._stopped.wait(), timeout=self._tick_seconds)
                except asyncio.TimeoutError:
                    continue
        except asyncio.CancelledError:
            return

    def _is_due(self, task_id: str, task: dict, state: dict, now: datetime) -> bool:
        blocked = self._guard_blocked_until.get(task_id)
        if blocked is not None and moment_utc(now) < blocked:
            return False
        schedule = task.get("schedule") or {}
        mode = str(schedule.get("mode") or "")
        if mode == "daily_at":
            daily_at = str(schedule.get("daily_at") or "")[:5]
            stamp = now.strftime("%H:%M")
            day_key = now.strftime("%Y-%m-%d")
            if stamp != daily_at:
                return False
            if self._fired_daily.get(task_id) == day_key:
                return False
            last = state.get("last_run_started_at")
            if last:
                try:
                    last_dt = self._clock.parse(str(last)).astimezone(now.tzinfo)
                    if last_dt.strftime("%Y-%m-%d") == day_key and last_dt.strftime("%H:%M") == daily_at:
                        return False
                except WindowClockError:
                    pass
            return True
        if mode == "interval_minutes":
            try:
                minutes = int(schedule.get("interval_minutes") or 0)
            except (TypeError, ValueError):
                return False
            if minutes < 1:
                return False
            last = state.get("last_run_started_at") or task.get("start_at")
            if not last:
                return True
            try:
                last_dt = self._clock.parse(str(last))
            except WindowClockError:
                return True
            now_utc = now.astimezone(timezone.utc)
            return now_utc - last_dt >= timedelta(minutes=minutes)
        return False

    def _mark_daily_fired(self, task_id: str, task: dict, now: datetime) -> None:
        schedule = task.get("schedule") or {}
        if str(schedule.get("mode") or "") == "daily_at":
            self._fired_daily[task_id] = now.strftime("%Y-%m-%d")

    def _backoff_guard_failure(self, task_id: str, task: dict, now: datetime) -> None:
        schedule = task.get("schedule") or {}
        mode = str(schedule.get("mode") or "")
        if mode == "daily_at":
            self._mark_daily_fired(task_id, task, now)
            return
        minutes = 1
        if mode == "interval_minutes":
            try:
                minutes = max(int(schedule.get("interval_minutes") or 1), 1)
            except (TypeError, ValueError):
                minutes = 1
        self._guard_blocked_until[task_id] = moment_utc(now) + timedelta(minutes=minutes)


def moment_utc(now: datetime) -> datetime:
    if now.tzinfo is None:
        return now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc)


_SCHEDULER: Optional[TaskScheduler] = None


def get_task_scheduler() -> TaskScheduler:
    global _SCHEDULER
    if _SCHEDULER is None:
        _SCHEDULER = TaskScheduler()
    return _SCHEDULER


def reset_task_scheduler() -> None:
    global _SCHEDULER
    _SCHEDULER = None
