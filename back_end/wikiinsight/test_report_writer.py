"""
test_report_writer.py — 日期文件名、json 字段、遗留页与 prompt_used。
"""
from __future__ import annotations

import json
from pathlib import Path

from back_end.wikiinsight.report_writer import ReportWriter
from back_end.wikiinsight.task_store import TaskStore


def _create(store: TaskStore) -> dict:
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": ["https://i.zte.com.cn/#/space/abc"],
            "prompt": "只写发布",
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


class TestReportWriter:
    def test_writes_dated_md_and_json(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        writer = ReportWriter(store)
        rel = writer.write(
            summary["id"],
            "2026-12-30.yml",
            window={"start": "2026-12-01T00:00:00+00:00", "end": "2026-12-30T01:00:00+00:00"},
            themes=["发布节奏", "接口变化", "遗留风险"],
            prompt_used="只写发布",
            leftover_pages=["p51"],
            compiled_paths=["raw/s/p1/content.md"],
        )
        assert rel == "reports/2026-12-30.md"
        reports = tmp_path / summary["id"] / "reports"
        md = (reports / "2026-12-30.md").read_text(encoding="utf-8")
        payload = json.loads((reports / "2026-12-30.json").read_text(encoding="utf-8"))
        assert "发布节奏" in md
        assert "p51" in md
        assert payload["prompt_used"] == "只写发布"
        assert payload["failures"] == ["p51"]
        assert payload["themes"] == ["发布节奏", "接口变化", "遗留风险"]
        assert payload["window"]["start"].startswith("2026-12-01")
        assert payload["sections"][0]["summary"]
        assert "的本轮变化" not in payload["sections"][0]["summary"]
        assert "wiki/" in md or "raw/" in md

    def test_notes_when_fewer_than_three_themes(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        writer = ReportWriter(store)
        writer.write(
            summary["id"],
            "2026-12-30.yml",
            window={"start": "2026-12-01T00:00:00+00:00", "end": "2026-12-30T01:00:00+00:00"},
            themes=["发布节奏"],
            prompt_used="只写发布",
            previous_themes=["旧主题"],
        )
        md = (tmp_path / summary["id"] / "reports" / "2026-12-30.md").read_text(encoding="utf-8")
        assert "材料不足" in md
        assert "去掉 旧主题" in md
