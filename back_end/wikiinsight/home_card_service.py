"""
HomeCardService — 按登录态和是否管理员组装首页卡片顺序。
链路位置：GET /wikiinsight/home/cards → 本类 → TaskStore。
当前范围：手册始终在；配置卡与加号仅管理员；已登录可看全部任务卡。
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from back_end.config.admin_config import AdminConfig
from back_end.wikiinsight.task_store import TaskStore


class HomeCardService:
    """首页卡片顺序由后端固定返回。"""

    def __init__(self, store: Optional[TaskStore] = None) -> None:
        self._store = store or TaskStore()

    def list_cards(self, user_id: Optional[str]) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = [
            {
                "kind": "manual",
                "id": "manual",
                "title": "帮助手册",
                "href": "/manual",
            }
        ]
        is_admin = bool(user_id) and AdminConfig.is_admin(user_id)
        if is_admin:
            items.append(
                {
                    "kind": "config",
                    "id": "config",
                    "title": "配置管理",
                    "action": "open_settings",
                }
            )
        if not user_id:
            return items
        for task in self._store.list_all_summaries():
            items.append(
                {
                    "kind": "task",
                    "id": task["id"],
                    "title": task["name"],
                    "status": task.get("status") or "idle",
                    "schedule_enabled": bool(task.get("schedule_enabled")),
                    "last_run_started_at": task.get("last_run_started_at"),
                    "latest_report_path": task.get("latest_report_path"),
                    "href": f"/tasks/{task['id']}",
                }
            )
        if is_admin:
            items.append(
                {
                    "kind": "add",
                    "id": "add",
                    "title": "新建任务",
                    "action": "create_task",
                }
            )
        return items
