"""
RunContextLoader — 每轮从磁盘重读 task.yml / state.yml，组装本轮系统指令。
链路位置：TaskRunner / LoadContextNode → 本类。
当前范围：地址、窗口、描述、常驻 prompt。不跑下载或编译。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from back_end.wikiinsight.task_store import TaskStore


@dataclass
class RunContext:
    task_id: str
    owner_user_id: str
    name: str
    urls: List[str]
    description: str
    prompt: str
    window_start: str
    schedule_enabled: bool
    task: Dict[str, Any]
    state: Dict[str, Any]

    @property
    def effective_prompt(self) -> str:
        text = (self.prompt or "").strip()
        if text:
            return text
        return (self.description or "").strip()

    def system_instruction(self, window_end: str) -> str:
        urls = "\n".join(f"- {u}" for u in self.urls)
        prompt = self.effective_prompt or "（无额外口径）"
        return (
            f"任务：{self.name}\n"
            f"窗口：[{self.window_start}, {window_end})\n"
            f"地址：\n{urls}\n"
            f"描述：{self.description or '（空）'}\n"
            f"常驻 prompt：{prompt}\n"
        )


class RunContextLoader:
    """每轮重读磁盘，不沿用上一轮对话。"""

    def __init__(self, store: Optional[TaskStore] = None) -> None:
        self._store = store or TaskStore()

    def load(self, task_id: str) -> RunContext:
        task = self._store.load_task(task_id)
        state = self._store.load_state(task_id)
        return RunContext(
            task_id=task_id,
            owner_user_id=str(task.get("owner_user_id") or ""),
            name=str(task.get("name") or task_id),
            urls=list(task.get("urls") or []),
            description=str(task.get("description") or ""),
            prompt=str(task.get("prompt") or ""),
            window_start=str(state.get("window_start") or task.get("start_at") or ""),
            schedule_enabled=bool(task.get("schedule_enabled")),
            task=task,
            state=state,
        )
