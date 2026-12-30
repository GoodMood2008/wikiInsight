"""
TaskRunner — 启动检测通过后后台跑完整一轮 workflow。
链路位置：POST /run、调度或停止本轮 → 本类 → TaskStartGuard / InsightRunWorkflow。
当前范围：同一任务同时只跑一轮。成功推进窗口；失败与取消不推进。节点结果不含 token。
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Set

from langchain_agentx.loop.run_context import (
    RunContext as LoopRunContext,
    install_run_context,
    register_spawned_task,
    reset_run_context,
)

from back_end.wikiinsight.icenter_page_client import ICenterPageClient
from back_end.wikiinsight.insight_constants import HEARTBEAT_INTERVAL_SEC, LINEAGE_ID
from back_end.wikiinsight.insight_run_workflow import InsightRunWorkflow, RunCanceledError
from back_end.wikiinsight.report_writer import ReportWriter
from back_end.wikiinsight.run_context_loader import RunContextLoader
from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.secret_payload_guard import SecretPayloadGuard
from back_end.wikiinsight.task_start_guard import TaskStartGuard
from back_end.wikiinsight.task_store import TaskConflictError, TaskStore
from back_end.wikiinsight.theme_keeper import ThemeKeeper
from back_end.wikiinsight.wiki_compiler import WikiCompiler
from back_end.wikiinsight.window_clock import WindowClock

logger = logging.getLogger(__name__)


class TaskRunnerError(RuntimeError):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class TaskRunner:
    """同一任务同时只跑一轮。"""

    def __init__(
        self,
        store: Optional[TaskStore] = None,
        guard: Optional[TaskStartGuard] = None,
        journal: Optional[RunJournal] = None,
        context_loader: Optional[RunContextLoader] = None,
        clock: Optional[WindowClock] = None,
        compiler: Optional[WikiCompiler] = None,
        theme_keeper: Optional[ThemeKeeper] = None,
        report_writer: Optional[ReportWriter] = None,
        client_factory=None,
        workflow: Optional[InsightRunWorkflow] = None,
    ) -> None:
        self._store = store or TaskStore()
        self._guard = guard or TaskStartGuard()
        self._journal = journal or RunJournal(self._store)
        self._context_loader = context_loader or RunContextLoader(self._store)
        self._clock = clock or WindowClock()
        self._compiler = compiler or WikiCompiler(self._journal)
        self._theme_keeper = theme_keeper or ThemeKeeper(self._store)
        self._report_writer = report_writer or ReportWriter(self._store)
        self._client_factory = client_factory or (
            lambda owner: ICenterPageClient(owner)
        )
        self._workflow = workflow
        self._locks: Set[str] = set()
        self._cancel_flags: Dict[str, asyncio.Event] = {}
        self._run_tasks: Dict[str, asyncio.Task] = {}
        self._l0: Dict[str, LoopRunContext] = {}
        self._run_holders: Dict[str, Dict[str, Any]] = {}

    def is_running(self, task_id: str) -> bool:
        if task_id in self._locks:
            return True
        try:
            state = self._store.load_state(task_id)
        except Exception:
            return False
        return str(state.get("status") or "") == "running"

    async def prepare_manual(self, task_id: str, actor_user_id: str) -> Dict[str, Any]:
        task = self._store.load_task(task_id)
        self._store.get_summary(task_id, actor_user_id)
        if self.is_running(task_id):
            raise TaskConflictError("任务已在运行")
        await self._guard.assert_can_start(task, actor_user_id, require_web_session=True)
        return task

    async def start_background(
        self,
        task_id: str,
        actor_user_id: Optional[str],
        trigger: str,
        require_web_session: bool,
    ) -> Dict[str, Any]:
        task = self._store.load_task(task_id)
        if actor_user_id:
            self._store.get_summary(task_id, actor_user_id)
        if self.is_running(task_id):
            raise TaskConflictError("任务已在运行")
        await self._guard.assert_can_start(
            task,
            actor_user_id,
            require_web_session=require_web_session,
        )
        self._claim_start(task_id)
        try:
            task_handle = asyncio.create_task(
                self.execute(task_id, trigger=trigger, already_claimed=True)
            )
        except Exception:
            self._release_claim(task_id)
            raise
        self._run_tasks[task_id] = task_handle
        return {"accepted": True, "task_id": task_id, "status": "running"}

    async def execute(
        self,
        task_id: str,
        trigger: str = "manual",
        already_claimed: bool = False,
    ) -> Dict[str, Any]:
        if already_claimed:
            if task_id not in self._locks:
                self._claim_start(task_id)
        else:
            if task_id in self._locks:
                raise TaskConflictError("任务已在运行")
            self._claim_start(task_id)
        cancel_event = self._cancel_flags.setdefault(task_id, asyncio.Event())
        current = asyncio.current_task()
        l0_token = None
        if current is not None:
            self._run_tasks[task_id] = current
            l0, l0_token = install_run_context(LoopRunContext(root_task=current))
            self._l0[task_id] = l0
        holder: Dict[str, Any] = self._run_holders.setdefault(task_id, {})
        heartbeat_task: Optional[asyncio.Task] = None
        try:
            heartbeat_task = asyncio.create_task(self._pulse(task_id, holder))
            register_spawned_task(heartbeat_task)
            workflow = self._workflow or InsightRunWorkflow(
                store=self._store,
                journal=self._journal,
                context_loader=self._context_loader,
                clock=self._clock,
                compiler=self._compiler,
                theme_keeper=self._theme_keeper,
                report_writer=self._report_writer,
                client_factory=self._client_factory,
                is_canceled=cancel_event.is_set,
                run_holder=holder,
                product_root=str(self._store.dir_of(task_id)),
                lineage_id=LINEAGE_ID,
            )
            result = await workflow.run(task_id, trigger=trigger)
            SecretPayloadGuard().assert_clean(result)
            return result
        except (RunCanceledError, asyncio.CancelledError):
            self._close_canceled(task_id, str(holder.get("run_name") or ""))
            if cancel_event.is_set():
                return {
                    "task_id": task_id,
                    "run_name": holder.get("run_name") or "",
                    "canceled": True,
                    "window_advanced": False,
                }
            raise
        except Exception as exc:
            logger.exception("task run failed task_id=%s", task_id)
            run_name = str(holder.get("run_name") or "")
            if run_name:
                self._journal.close_run(
                    task_id,
                    run_name,
                    status="failed",
                    dashboard_status="failed",
                    last_run_status="failed",
                    last_error=str(exc),
                    window_advanced=False,
                )
            else:
                state = self._store.load_state(task_id)
                state["status"] = "failed"
                state["last_run_status"] = "failed"
                state["last_error"] = str(exc)
                self._store.write_state(task_id, state)
            raise
        finally:
            if heartbeat_task:
                heartbeat_task.cancel()
            if l0_token is not None:
                reset_run_context(l0_token, owner=self._l0.get(task_id))
            self._locks.discard(task_id)
            self._cancel_flags.pop(task_id, None)
            self._run_tasks.pop(task_id, None)
            self._l0.pop(task_id, None)
            self._run_holders.pop(task_id, None)

    async def cancel_current(self, task_id: str) -> None:
        if task_id not in self._locks and not self.is_running(task_id):
            raise TaskConflictError("当前没有运行")
        flag = self._cancel_flags.get(task_id)
        if flag is not None:
            flag.set()
        holder = self._run_holders.get(task_id) or {}
        wf_ctx = holder.get("wf_ctx")
        if wf_ctx is not None:
            wf_ctx.cancel_source = "workflow_stop"
            await wf_ctx.cancel_tree()
        l0 = self._l0.get(task_id)
        if l0 is not None:
            l0.cancel_source = "workflow_stop"
            await l0.cancel_tree()
        handle = self._run_tasks.get(task_id)
        current = asyncio.current_task()
        if handle is not None and handle is not current and not handle.done():
            handle.cancel()
            try:
                await handle
            except (asyncio.CancelledError, RunCanceledError):
                pass
            except Exception:
                logger.exception("cancel wait failed task_id=%s", task_id)
        holder = self._run_holders.get(task_id) or holder
        self._close_canceled(task_id, str(holder.get("run_name") or ""))
        self._locks.discard(task_id)

    def _claim_start(self, task_id: str) -> None:
        if task_id in self._locks:
            raise TaskConflictError("任务已在运行")
        self._locks.add(task_id)
        self._cancel_flags[task_id] = asyncio.Event()
        self._run_holders[task_id] = {}
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        state = self._store.load_state(task_id)
        state["status"] = "running"
        state["phase"] = "starting"
        state["heartbeat_at"] = now
        state["last_error"] = None
        self._store.write_state(task_id, state)

    def _release_claim(self, task_id: str) -> None:
        self._locks.discard(task_id)
        self._cancel_flags.pop(task_id, None)
        self._run_holders.pop(task_id, None)
        try:
            state = self._store.load_state(task_id)
        except Exception:
            return
        if str(state.get("status") or "") == "running":
            state["status"] = "idle"
            state["phase"] = None
            self._store.write_state(task_id, state)

    def _close_canceled(self, task_id: str, run_name: str) -> None:
        try:
            state = self._store.load_state(task_id)
        except Exception:
            return
        if str(state.get("last_run_status") or "") == "canceled" and str(state.get("status") or "") == "canceled":
            return
        if run_name:
            try:
                self._journal.close_run(
                    task_id,
                    run_name,
                    status="canceled",
                    dashboard_status="canceled",
                    last_run_status="canceled",
                    last_error="用户停止本轮",
                    window_advanced=False,
                )
                return
            except Exception:
                logger.exception("close canceled run failed task_id=%s", task_id)
        state["status"] = "canceled"
        state["last_run_status"] = "canceled"
        state["last_error"] = "用户停止本轮"
        state["phase"] = None
        self._store.write_state(task_id, state)

    async def _pulse(self, task_id: str, holder: Dict[str, Any]) -> None:
        try:
            while True:
                await asyncio.sleep(HEARTBEAT_INTERVAL_SEC)
                run_name = str(holder.get("run_name") or "")
                if run_name:
                    self._journal.heartbeat(task_id, run_name)
        except asyncio.CancelledError:
            return


_RUNNER: Optional[TaskRunner] = None


def get_task_runner() -> TaskRunner:
    global _RUNNER
    if _RUNNER is None:
        _RUNNER = TaskRunner()
    return _RUNNER


def reset_task_runner() -> None:
    global _RUNNER
    _RUNNER = None
