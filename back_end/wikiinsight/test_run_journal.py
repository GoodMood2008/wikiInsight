"""
test_run_journal.py — 开轮、compile_queue、compiled_paths 与收口。
"""
from __future__ import annotations

from pathlib import Path

from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_store import TaskStore


def _payload():
    return {
        "name": "发布跟踪",
        "urls": ["https://i.zte.com.cn/#/space/abc"],
        "start_at": "2026-12-01T00:00:00+00:00",
        "schedule": {"mode": "daily_at", "daily_at": "09:00"},
    }


class TestRunJournal:
    def test_start_and_compile_progress(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = store.create("u1", _payload())
        journal = RunJournal(store)
        run_name = journal.start_run(
            summary["id"],
            trigger="manual",
            run_started_at="2026-12-30T01:02:03+00:00",
            window_start="2026-12-01T00:00:00+00:00",
            window_end="2026-12-30T01:02:03+00:00",
        )
        assert run_name == "2026-12-30.yml"
        journal.update_progress(
            summary["id"],
            run_name,
            compile_queue=["raw/s/p1/content.md", "raw/s/p2/content.md"],
            compiled_paths=["raw/s/p1/content.md"],
            progress={"found": 2, "downloaded": 2, "compiled": 1, "failed": 0},
        )
        remain = journal.remaining_compile_paths(summary["id"], run_name)
        assert remain == ["raw/s/p2/content.md"]
        journal.close_run(
            summary["id"],
            run_name,
            status="success",
            dashboard_status="idle",
            last_run_status="success",
        )
        state = store.load_state(summary["id"])
        assert state["status"] == "idle"
        assert state["window_start"] == "2026-12-01T00:00:00+00:00"
