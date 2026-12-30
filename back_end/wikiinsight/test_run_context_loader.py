"""
test_run_context_loader.py — 每轮从磁盘重读 prompt，空 prompt 回退描述。
"""
from __future__ import annotations

from pathlib import Path

from back_end.wikiinsight.run_context_loader import RunContextLoader
from back_end.wikiinsight.task_store import TaskStore


class TestRunContextLoader:
    def test_reload_prompt_from_disk(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create(
            "u1",
            {
                "name": "发布跟踪",
                "urls": ["https://i.zte.com.cn/#/space/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/wiki/page/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/view"],
                "description": "给人看",
                "prompt": "只写发布变化",
                "start_at": "2026-12-01T00:00:00+00:00",
                "schedule": {"mode": "daily_at", "daily_at": "09:00"},
            },
        )
        loader = RunContextLoader(store)
        ctx = loader.load(summary["id"])
        assert ctx.prompt == "只写发布变化"
        text = ctx.system_instruction("2026-12-30T00:00:00+00:00")
        assert "只写发布变化" in text
        store.update(summary["id"], "10041713", {"prompt": ""})
        ctx2 = loader.load(summary["id"])
        assert ctx2.effective_prompt == "给人看"
