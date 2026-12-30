"""
TaskStore — 创建任务目录并读写 task.yml / state.yml。
链路位置：tasks 路由 / HomeCardService → 本类 → .wiki_insight/tasks/<id>/。
当前范围：CRUD、权限字段、running 锁判断。构造时把遗留任务所有者对齐到唯一管理员。不下载、不编译。
"""
from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from back_end.config.admin_config import DEFAULT_ADMIN_ID, AdminConfig
from back_end.config.settings import get_tasks_root
from back_end.tools.file_utils import safe_read_yaml, safe_write_text

_TASK_SUBDIRS = ("runs", "raw", "wiki", "reports")


class TaskStoreError(ValueError):
    """任务配置或状态不合法。"""


class TaskNotFoundError(FileNotFoundError):
    """任务目录不存在。"""


class TaskPermissionError(PermissionError):
    """当前用户不能读或改该任务。"""


class TaskConflictError(RuntimeError):
    """running 时不允许改删。"""


class TaskStore:
    """每任务一套独立目录。"""

    def __init__(self, tasks_root: Optional[str] = None) -> None:
        self._root = Path(tasks_root or get_tasks_root())
        self.align_owners_to_admin()

    @property
    def root(self) -> Path:
        return self._root

    def dir_of(self, task_id: str) -> Path:
        return self._root / task_id

    def create(self, owner_user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        task = self._normalize_create(owner_user_id, payload)
        task_id = task["id"]
        task_dir = self.dir_of(task_id)
        if task_dir.exists():
            raise TaskStoreError("任务目录已存在")
        task_dir.mkdir(parents=True, exist_ok=False)
        for name in _TASK_SUBDIRS:
            (task_dir / name).mkdir(parents=True, exist_ok=True)
        self._write_yaml(task_dir / "task.yml", task)
        state = {
            "window_start": task["start_at"],
            "status": "idle",
            "last_run_started_at": None,
            "last_run_status": None,
            "last_success_started_at": None,
            "themes": [],
            "last_error": None,
            "phase": None,
            "heartbeat_at": None,
            "progress": None,
            "last_run_path": None,
            "latest_report_path": None,
        }
        self._write_yaml(task_dir / "state.yml", state)
        return self.get_summary(task_id, owner_user_id)

    def list_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        if not self._root.exists():
            return []
        items: List[Dict[str, Any]] = []
        for child in sorted(self._root.iterdir()):
            if not child.is_dir():
                continue
            task_file = child / "task.yml"
            if not task_file.is_file():
                continue
            task = self._read_yaml(task_file)
            if str(task.get("owner_user_id") or "") != user_id:
                continue
            items.append(self._summary_from_disk(child.name))
        return items

    def list_all_summaries(self) -> List[Dict[str, Any]]:
        return [self._summary_from_disk(task_id) for task_id in self.list_all_ids()]

    def list_all_ids(self) -> List[str]:
        if not self._root.exists():
            return []
        ids: List[str] = []
        for child in sorted(self._root.iterdir()):
            if child.is_dir() and (child / "task.yml").is_file():
                ids.append(child.name)
        return ids

    def align_owners_to_admin(self) -> int:
        """权限改前留下的任务，所有者改回唯一管理员，启动检测才能用管理员凭据和模型。"""
        changed = 0
        for task_id in self.list_all_ids():
            path = self.dir_of(task_id) / "task.yml"
            task = self._read_yaml(path)
            owner = str(task.get("owner_user_id") or "").strip()
            if owner == DEFAULT_ADMIN_ID:
                continue
            task["owner_user_id"] = DEFAULT_ADMIN_ID
            self._write_yaml(path, task)
            changed += 1
        return changed

    def set_schedule_enabled(self, task_id: str, actor_user_id: str, enabled: bool) -> Dict[str, Any]:
        self._assert_writable(task_id, actor_user_id)
        task = self.load_task(task_id)
        task["schedule_enabled"] = bool(enabled)
        self.write_task(task_id, task)
        return self.get_summary(task_id, actor_user_id)

    def get_summary(self, task_id: str, actor_user_id: str) -> Dict[str, Any]:
        self._assert_readable(task_id, actor_user_id)
        return self._summary_from_disk(task_id)

    def load_task(self, task_id: str) -> Dict[str, Any]:
        path = self.dir_of(task_id) / "task.yml"
        if not path.is_file():
            raise TaskNotFoundError(task_id)
        return self._read_yaml(path)

    def load_state(self, task_id: str) -> Dict[str, Any]:
        path = self.dir_of(task_id) / "state.yml"
        if not path.is_file():
            raise TaskNotFoundError(task_id)
        return self._read_yaml(path)

    def write_state(self, task_id: str, state: Dict[str, Any]) -> None:
        path = self.dir_of(task_id) / "state.yml"
        if not path.parent.is_dir():
            raise TaskNotFoundError(task_id)
        self._write_yaml(path, state)

    def write_task(self, task_id: str, task: Dict[str, Any]) -> None:
        path = self.dir_of(task_id) / "task.yml"
        if not path.parent.is_dir():
            raise TaskNotFoundError(task_id)
        self._write_yaml(path, task)

    def update(self, task_id: str, actor_user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        self._assert_writable(task_id, actor_user_id)
        if "start_at" in payload:
            raise TaskStoreError("编辑任务不能改 start_at")
        state = self.load_state(task_id)
        if str(state.get("status") or "") == "running":
            raise TaskConflictError("任务运行中，不能修改")
        task = self.load_task(task_id)
        if "name" in payload:
            task["name"] = self._require_name(payload.get("name"))
        if "urls" in payload:
            task["urls"] = self._require_urls(payload.get("urls"))
        if "description" in payload:
            task["description"] = self._optional_text(payload.get("description"), 500, "description")
        if "prompt" in payload:
            task["prompt"] = self._optional_text(payload.get("prompt"), 4000, "prompt")
        if "schedule" in payload:
            task["schedule"] = self._require_schedule(payload.get("schedule"))
        self.write_task(task_id, task)
        return self.get_summary(task_id, actor_user_id)

    def delete(self, task_id: str, actor_user_id: str) -> None:
        self._assert_writable(task_id, actor_user_id)
        state = self.load_state(task_id)
        if str(state.get("status") or "") == "running":
            raise TaskConflictError("任务运行中，不能删除")
        shutil.rmtree(self.dir_of(task_id))

    def _summary_from_disk(self, task_id: str) -> Dict[str, Any]:
        task = self.load_task(task_id)
        state = self.load_state(task_id)
        return {
            "id": task.get("id") or task_id,
            "owner_user_id": task.get("owner_user_id"),
            "name": task.get("name"),
            "urls": list(task.get("urls") or []),
            "description": task.get("description") or "",
            "prompt": task.get("prompt") or "",
            "start_at": task.get("start_at"),
            "schedule": task.get("schedule") or {},
            "schedule_enabled": bool(task.get("schedule_enabled")),
            "status": state.get("status") or "idle",
            "last_run_started_at": state.get("last_run_started_at"),
            "latest_report_path": state.get("latest_report_path"),
            "window_start": state.get("window_start"),
        }

    def _assert_readable(self, task_id: str, actor_user_id: str) -> None:
        self.load_task(task_id)
        if not str(actor_user_id or "").strip():
            raise TaskPermissionError("无权访问该任务")

    def _assert_writable(self, task_id: str, actor_user_id: str) -> None:
        self.load_task(task_id)
        if AdminConfig.is_admin(actor_user_id):
            return
        raise TaskPermissionError("无权修改该任务")

    def _normalize_create(self, owner_user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        owner = (owner_user_id or "").strip()
        if not owner:
            raise TaskStoreError("缺少所有者")
        start_at = str(payload.get("start_at") or "").strip()
        if not start_at:
            raise TaskStoreError("start_at 必填")
        self._parse_iso(start_at)
        return {
            "id": uuid.uuid4().hex[:12],
            "owner_user_id": owner,
            "name": self._require_name(payload.get("name")),
            "urls": self._require_urls(payload.get("urls")),
            "description": self._optional_text(payload.get("description"), 500, "description"),
            "prompt": self._optional_text(payload.get("prompt"), 4000, "prompt"),
            "start_at": start_at,
            "schedule": self._require_schedule(payload.get("schedule")),
            "schedule_enabled": False,
        }

    def _require_name(self, value: Any) -> str:
        name = str(value or "").strip()
        if not name or len(name) > 80:
            raise TaskStoreError("名称长度须为 1–80 字")
        return name

    def _require_urls(self, value: Any) -> List[str]:
        if not isinstance(value, list) or not value:
            raise TaskStoreError("至少填写一个 iCenter 地址")
        urls = [str(item).strip() for item in value if str(item).strip()]
        if not urls:
            raise TaskStoreError("至少填写一个 iCenter 地址")
        return urls

    def _optional_text(self, value: Any, limit: int, field: str) -> str:
        text = "" if value is None else str(value)
        if len(text) > limit:
            raise TaskStoreError(f"{field} 超出长度限制")
        return text

    def _require_schedule(self, value: Any) -> Dict[str, Any]:
        if not isinstance(value, dict):
            raise TaskStoreError("定时配置无效")
        mode = str(value.get("mode") or value.get("kind") or "").strip()
        if mode == "daily_at":
            daily_at = str(value.get("daily_at") or "").strip()
            if len(daily_at) < 4:
                raise TaskStoreError("daily_at 无效")
            return {"mode": "daily_at", "daily_at": daily_at}
        if mode == "interval_minutes":
            try:
                minutes = int(value.get("interval_minutes"))
            except (TypeError, ValueError) as exc:
                raise TaskStoreError("interval_minutes 无效") from exc
            if minutes < 1:
                raise TaskStoreError("interval_minutes 须大于 0")
            return {"mode": "interval_minutes", "interval_minutes": minutes}
        raise TaskStoreError("定时只支持 daily_at 或 interval_minutes")

    def _parse_iso(self, value: str) -> None:
        text = value.replace("Z", "+00:00")
        try:
            datetime.fromisoformat(text)
        except ValueError as exc:
            raise TaskStoreError("start_at 须为 ISO8601") from exc

    def _read_yaml(self, path: Path) -> Dict[str, Any]:
        data = yaml.safe_load(safe_read_yaml(path)) or {}
        if not isinstance(data, dict):
            raise TaskStoreError(f"YAML 不是对象: {path}")
        return data

    def _write_yaml(self, path: Path, data: Dict[str, Any]) -> None:
        text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
        safe_write_text(path, text)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
