"""
test_theme_keeper.py — 主题写入 state.yml，最多 5 条，材料不足允许少于 3。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.theme_keeper import HeuristicThemeRunner, ThemeKeeper


def _create(store: TaskStore) -> dict:
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": ["https://i.zte.com.cn/#/space/abc"],
            "description": "给人看的描述",
            "prompt": "",
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


class _FixedRunner:
    def __init__(self, themes):
        self.themes = themes
        self.seen_prompt = ""

    async def identify(self, task_dir: Path, system_prompt: str, wiki_excerpt: str):
        self.seen_prompt = system_prompt
        return list(self.themes)


class TestThemeKeeper:
    @pytest.mark.asyncio
    async def test_writes_three_to_five_themes(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        wiki = tmp_path / summary["id"] / "wiki"
        (wiki / "index.md").write_text("# Knowledge Base Index\n## 发布节奏\n## 接口变化\n", encoding="utf-8")
        keeper = ThemeKeeper(store, runner=HeuristicThemeRunner())
        themes = await keeper.update_themes(summary["id"], "给人看的描述", "u1")
        assert 1 <= len(themes) <= 5
        assert "主题1" not in themes
        assert store.load_state(summary["id"])["themes"] == themes

    @pytest.mark.asyncio
    async def test_uses_injected_prompt(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _FixedRunner(["主题甲", "主题乙", "主题丙"])
        keeper = ThemeKeeper(store, runner=runner)
        await keeper.update_themes(summary["id"], "只写发布", "u1")
        assert runner.seen_prompt == "只写发布"
        assert store.load_state(summary["id"])["themes"] == ["主题甲", "主题乙", "主题丙"]
