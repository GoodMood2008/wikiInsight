"""
TaskBrowser — 列出任务目录树并按相对路径只读文件。
链路位置：GET tree / file / status → 本类。
当前范围：含 runs/。不改 raw/、wiki/ 或 runs/ 内容。
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from back_end.tools.file_utils import safe_read_text
from back_end.wikiinsight.insight_constants import HEARTBEAT_STALE_SEC
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.window_clock import WindowClock, WindowClockError

_VISIBLE_ROOTS = ("task.yml", "state.yml", "runs", "raw", "wiki", "reports")


class TaskBrowserError(ValueError):
    """路径越界或文件不可读。"""


class TaskBrowser:
    """目录浏览只读。"""

    def __init__(self, store: Optional[TaskStore] = None) -> None:
        self._store = store or TaskStore()
        self._clock = WindowClock()

    def tree(self, task_id: str, actor_user_id: str) -> Dict[str, Any]:
        self._store.get_summary(task_id, actor_user_id)
        root = self._store.dir_of(task_id)
        nodes = [self._node(root, root / name) for name in _VISIBLE_ROOTS if (root / name).exists()]
        return {"task_id": task_id, "nodes": nodes}

    def read_file(self, task_id: str, actor_user_id: str, rel_path: str) -> Dict[str, Any]:
        self._store.get_summary(task_id, actor_user_id)
        target = self._resolve(task_id, rel_path)
        if not target.is_file():
            raise FileNotFoundError(rel_path)
        return {
            "path": rel_path,
            "content": safe_read_text(target),
        }

    def status(self, task_id: str, actor_user_id: str) -> Dict[str, Any]:
        summary = self._store.get_summary(task_id, actor_user_id)
        state = self._store.load_state(task_id)
        heartbeat = state.get("heartbeat_at")
        stale = False
        if str(state.get("status") or "") == "running" and heartbeat:
            try:
                beat = self._clock.parse(str(heartbeat))
                stale = (datetime.now(timezone.utc) - beat).total_seconds() > HEARTBEAT_STALE_SEC
            except WindowClockError:
                stale = True
        return {
            "task_id": task_id,
            "status": state.get("status") or "idle",
            "phase": state.get("phase"),
            "heartbeat_at": heartbeat,
            "heartbeat_stale": stale,
            "progress": state.get("progress"),
            "schedule_enabled": bool(summary.get("schedule_enabled")),
            "window_start": state.get("window_start"),
            "last_run_status": state.get("last_run_status"),
            "last_success_started_at": state.get("last_success_started_at"),
            "last_error": state.get("last_error"),
            "latest_report_path": state.get("latest_report_path"),
            "last_run_path": state.get("last_run_path"),
            "last_run_started_at": state.get("last_run_started_at"),
        }

    def _resolve(self, task_id: str, rel_path: str) -> Path:
        root = self._store.dir_of(task_id).resolve()
        text = (rel_path or "").strip().lstrip("/")
        if not text or ".." in Path(text).parts:
            raise TaskBrowserError("路径越界")
        target = (root / text).resolve()
        if target != root and root not in target.parents:
            raise TaskBrowserError("路径越界")
        return target

    def _node(self, root: Path, path: Path) -> Dict[str, Any]:
        rel = str(path.relative_to(root)).replace("\\", "/")
        if path.is_dir():
            children = [
                self._node(root, child)
                for child in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name))
            ]
            return {"name": path.name, "path": rel, "type": "dir", "children": children}
        return {"name": path.name, "path": rel, "type": "file"}
