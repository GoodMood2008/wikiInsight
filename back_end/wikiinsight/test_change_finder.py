"""
test_change_finder.py — 窗口内变化页与超 50 页截断。
"""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.change_finder import ChangeFinder
from back_end.wikiinsight.window_clock import WindowClock


class _FakeClient:
    def __init__(self, pages: dict, children: dict) -> None:
        self.pages = pages
        self.children = children

    async def get_page(self, space_id: str, page_id: str) -> dict:
        return self.pages[page_id]

    async def list_children(self, space_id: str, page_id: str) -> list:
        return self.children.get(page_id, [])


class TestChangeFinder:
    @pytest.mark.asyncio
    async def test_window_filters_pages(self) -> None:
        space = "a" * 32
        root = "b" * 32
        child = "c" * 32
        pages = {
            root: {
                "title": "根",
                "update_date": "2026-11-01T00:00:00+00:00",
                "parent_page_id": "",
            },
            child: {
                "title": "子",
                "update_date": "2026-12-01T12:00:00+00:00",
                "parent_page_id": root,
            },
        }
        client = _FakeClient(pages, {root: [{"id": child}], child: []})
        finder = ChangeFinder(client)  # type: ignore[arg-type]
        window = WindowClock().open_window(
            "2026-12-01T00:00:00+00:00",
            "2026-12-02T00:00:00+00:00",
        )
        result = await finder.find(
            [f"https://i.zte.com.cn/#/space/{space}/wiki/page/{root}/view"],
            window,
        )
        assert [p.page_id for p in result.changed] == [child]
        assert result.truncated is False

    @pytest.mark.asyncio
    async def test_truncates_over_limit(self) -> None:
        space = "a" * 32
        root = "b" * 32
        pages = {
            root: {
                "title": "根",
                "update_date": "2026-12-01T01:00:00+00:00",
                "parent_page_id": "",
            }
        }
        children = {root: []}
        for i in range(51):
            pid = f"{i:032x}"
            pages[pid] = {
                "title": f"p{i}",
                "update_date": "2026-12-01T02:00:00+00:00",
                "parent_page_id": root,
            }
            children[root].append({"id": pid})
            children[pid] = []
        finder = ChangeFinder(_FakeClient(pages, children), limit=50)  # type: ignore[arg-type]
        window = WindowClock().open_window(
            "2026-12-01T00:00:00+00:00",
            "2026-12-02T00:00:00+00:00",
        )
        url = f"https://i.zte.com.cn/#/space/{space}/wiki/page/{root}/view"
        result = await finder.find([url], window)
        assert result.truncated is True
        assert len(result.changed) == 50
        assert len(result.leftover) == 2
