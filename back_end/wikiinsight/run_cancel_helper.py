"""
RunCancelHelper — 停止本轮：标记 canceled、cancel_tree(L0)、释放任务锁。
链路位置：POST /stop → 本类 → TaskRunner。
当前范围：不改 schedule_enabled。当前没有运行返回冲突。
"""
from __future__ import annotations

from typing import Optional

from back_end.wikiinsight.task_store import TaskConflictError, TaskStore


class RunCancelHelper:
    """Stop 收口。"""

    def __init__(self, store: Optional[TaskStore] = None, runner=None) -> None:
        self._store = store or TaskStore()
        self._runner = runner

    async def stop(self, task_id: str, actor_user_id: str) -> dict:
        self._store.get_summary(task_id, actor_user_id)
        runner = self._runner
        if runner is None:
            from back_end.wikiinsight.task_runner import get_task_runner

            runner = get_task_runner()
        if not runner.is_running(task_id):
            raise TaskConflictError("当前没有运行")
        await runner.cancel_current(task_id)
        return {"task_id": task_id, "status": "canceled"}
