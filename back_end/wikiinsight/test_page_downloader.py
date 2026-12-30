"""
test_page_downloader.py — raw/ 写 meta.md，变化页写 content.md。
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from back_end.wikiinsight.change_finder import PageSnapshot
from back_end.wikiinsight.page_downloader import PageDownloader


class _FakeClient:
    async def get_page(self, space_id: str, page_id: str) -> dict:
        return {"markdown": f"内容 {page_id}", "title": page_id}


class TestPageDownloader:
    @pytest.mark.asyncio
    async def test_writes_meta_and_content_for_changed(self, tmp_path: Path) -> None:
        page = PageSnapshot(
            space_id="s1",
            page_id="p1",
            title="标题",
            update_date="2026-12-01T00:00:00+00:00",
            parent_page_id="",
            url="https://i.zte.com.cn/p1",
            changed=True,
        )
        skipped = PageSnapshot(
            space_id="s1",
            page_id="p2",
            title="旧页",
            update_date="2026-11-01T00:00:00+00:00",
            parent_page_id="p1",
            url="https://i.zte.com.cn/p2",
            changed=False,
        )
        downloader = PageDownloader(_FakeClient())  # type: ignore[arg-type]
        written = await downloader.download(tmp_path, [page, skipped], [page])
        assert written == ["raw/s1/p1/content.md"]
        meta = yaml.safe_load((tmp_path / "raw/s1/p1/meta.md").read_text(encoding="utf-8"))
        assert meta["page_id"] == "p1"
        assert (tmp_path / "raw/s1/p1/content.md").is_file()
        assert (tmp_path / "raw/s1/p2/meta.md").is_file()
        assert not (tmp_path / "raw/s1/p2/content.md").exists()
