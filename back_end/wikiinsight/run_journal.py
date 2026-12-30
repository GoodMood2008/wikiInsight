"""
RunJournal — 写 state.yml 当前看板与 runs/ 每轮记录。
链路位置：TaskRunner → 本类 → 任务目录。
当前范围：开轮、心跳、进度、compile_queue / compiled_paths、收口。推进窗口与报告路径由调用方传入。
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from back_end.tools.file_utils import safe_read_yaml, safe_write_text
from back_end.wikiinsight.task_store import TaskStore


class RunJournal:
    """磁盘是观测权威。"""

    def __init__(self, store: Optional[TaskStore] = None) -> None:
        self._store = store or TaskStore()

    def start_run(
        self,
        task_id: str,
        *,
        trigger: str,
        run_started_at: str,
        window_start: str,
        window_end: str,
    ) -> str:
        task_dir = self._store.dir_of(task_id)
        run_name = self._next_run_name(task_dir / "runs", run_started_at)
        record = {
            "run_started_at": run_started_at,
            "trigger": trigger,
            "window": {"start": window_start, "end": window_end},
            "status": "running",
            "phase": "open_window",
            "progress": {"found": 0, "downloaded": 0, "compiled": 0, "failed": 0},
            "compile_queue": [],
            "compiled_paths": [],
            "leftover_pages": [],
            "last_error": None,
            "window_advanced": False,
            "report_path": None,
            "heartbeat_at": run_started_at,
        }
        self._write_yaml(task_dir / "runs" / run_name, record)
        state = self._store.load_state(task_id)
        state.update(
            {
                "status": "running",
                "phase": "open_window",
                "heartbeat_at": run_started_at,
                "progress": record["progress"],
                "last_run_started_at": run_started_at,
                "last_run_path": f"runs/{run_name}",
                "last_error": None,
            }
        )
        self._store.write_state(task_id, state)
        return run_name

    def heartbeat(self, task_id: str, run_name: str, phase: Optional[str] = None) -> None:
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        record = self.load_run(task_id, run_name)
        if record.get("status") != "running":
            return
        record["heartbeat_at"] = now
        if phase:
            record["phase"] = phase
        self._write_yaml(self._run_path(task_id, run_name), record)
        state = self._store.load_state(task_id)
        state["heartbeat_at"] = now
        if phase:
            state["phase"] = phase
        self._store.write_state(task_id, state)

    def update_progress(
        self,
        task_id: str,
        run_name: str,
        *,
        phase: Optional[str] = None,
        progress: Optional[Dict[str, Any]] = None,
        compile_queue: Optional[List[str]] = None,
        compiled_paths: Optional[List[str]] = None,
        leftover_pages: Optional[List[str]] = None,
    ) -> None:
        record = self.load_run(task_id, run_name)
        if phase:
            record["phase"] = phase
        if progress is not None:
            record["progress"] = progress
        if compile_queue is not None:
            record["compile_queue"] = list(compile_queue)
        if compiled_paths is not None:
            record["compiled_paths"] = list(compiled_paths)
        if leftover_pages is not None:
            record["leftover_pages"] = list(leftover_pages)
        now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        record["heartbeat_at"] = now
        self._write_yaml(self._run_path(task_id, run_name), record)
        state = self._store.load_state(task_id)
        if phase:
            state["phase"] = phase
        if progress is not None:
            state["progress"] = progress
        state["heartbeat_at"] = now
        self._store.write_state(task_id, state)

    def close_run(
        self,
        task_id: str,
        run_name: str,
        *,
        status: str,
        dashboard_status: str,
        last_run_status: str,
        last_error: Optional[str] = None,
        window_advanced: bool = False,
        report_path: Optional[str] = None,
        window_start: Optional[str] = None,
    ) -> None:
        record = self.load_run(task_id, run_name)
        record["status"] = status
        record["last_error"] = last_error
        record["window_advanced"] = window_advanced
        record["report_path"] = report_path
        self._write_yaml(self._run_path(task_id, run_name), record)
        state = self._store.load_state(task_id)
        state["status"] = dashboard_status
        state["last_run_status"] = last_run_status
        state["last_error"] = last_error
        state["phase"] = None
        if window_start:
            state["window_start"] = window_start
        if last_run_status == "success":
            state["last_success_started_at"] = record.get("run_started_at")
        if report_path:
            state["latest_report_path"] = report_path
        self._store.write_state(task_id, state)

    def load_run(self, task_id: str, run_name: str) -> Dict[str, Any]:
        return self._read_yaml(self._run_path(task_id, run_name))

    def remaining_compile_paths(self, task_id: str, run_name: str) -> List[str]:
        record = self.load_run(task_id, run_name)
        compiled = set(record.get("compiled_paths") or [])
        return [p for p in (record.get("compile_queue") or []) if p not in compiled]

    def _next_run_name(self, runs_dir: Path, run_started_at: str) -> str:
        runs_dir.mkdir(parents=True, exist_ok=True)
        day = run_started_at[:10]
        first = f"{day}.yml"
        if not (runs_dir / first).exists():
            return first
        stamp = run_started_at[11:16].replace(":", "") or "0000"
        candidate = f"{day}-{stamp}.yml"
        if not (runs_dir / candidate).exists():
            return candidate
        idx = 2
        while (runs_dir / f"{day}-{stamp}-{idx}.yml").exists():
            idx += 1
        return f"{day}-{stamp}-{idx}.yml"

    def _run_path(self, task_id: str, run_name: str) -> Path:
        return self._store.dir_of(task_id) / "runs" / run_name

    def _read_yaml(self, path: Path) -> Dict[str, Any]:
        data = yaml.safe_load(safe_read_yaml(path)) or {}
        if not isinstance(data, dict):
            return {}
        return data

    def _write_yaml(self, path: Path, data: Dict[str, Any]) -> None:
        safe_write_text(path, yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
