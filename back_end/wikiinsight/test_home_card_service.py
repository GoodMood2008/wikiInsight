"""
test_home_card_service.py — 未登录只有手册；普通用户只看任务；管理员有配置卡和加号。
"""
from __future__ import annotations

from pathlib import Path

from back_end.wikiinsight.home_card_service import HomeCardService
from back_end.wikiinsight.task_store import TaskStore


def _payload(name: str) -> dict:
    return {
        "name": name,
        "urls": ["https://i.zte.com.cn/#/space/abc"],
        "description": "",
        "prompt": "",
        "start_at": "2026-12-01T00:00:00+00:00",
        "schedule": {"mode": "interval_minutes", "interval_minutes": 30},
    }


class TestHomeCardService:
    def test_anonymous_cards(self, tmp_path: Path) -> None:
        service = HomeCardService(TaskStore(str(tmp_path)))
        kinds = [item["kind"] for item in service.list_cards(None)]
        assert kinds == ["manual"]

    def test_regular_user_sees_tasks_without_config_or_add(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        store.create("10041713", _payload("任务A"))
        store.create("10041713", _payload("任务B"))
        service = HomeCardService(store)
        cards = service.list_cards("u1")
        kinds = [item["kind"] for item in cards]
        assert kinds[0] == "manual"
        assert "config" not in kinds
        assert "add" not in kinds
        assert kinds.count("task") == 2

    def test_admin_add_is_last(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        store.create("10041713", _payload("任务A"))
        store.create("10041713", _payload("任务B"))
        service = HomeCardService(store)
        cards = service.list_cards("10041713")
        kinds = [item["kind"] for item in cards]
        assert kinds[0] == "manual"
        assert kinds[1] == "config"
        assert kinds[-1] == "add"
        assert kinds.count("task") == 2
        assert cards[-2]["kind"] == "task"
        assert cards[2]["href"].startswith("/tasks/")
        assert cards[2]["schedule_enabled"] is False
