"""
test_insight_run_workflow.py — 固定节点顺序、成功推进、缺锚点失败、结果不含 token。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from back_end.wikiinsight.insight_run_workflow import InsightRunWorkflow, InsightRunWorkflowError
from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.theme_keeper import HeuristicThemeRunner, ThemeKeeper
from back_end.wikiinsight.wiki_compiler import WikiCompiler


class _FakeClient:
    async def get_page(self, space_id: str, page_id: str) -> dict:
        return {
            "title": "根页",
            "update_date": "2026-12-15T00:00:00+00:00",
            "parent_page_id": "",
            "markdown": "页面正文",
        }

    async def list_children(self, space_id: str, page_id: str) -> list:
        return []

    async def aclose(self) -> None:
        return None


class _FakeRunner:
    async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
        wiki = Path(task_dir) / "wiki"
        wiki.mkdir(parents=True, exist_ok=True)
        (wiki / "index.md").write_text("# Knowledge Base Index\n## 发布\n", encoding="utf-8")
        log = wiki / "log.md"
        previous = log.read_text(encoding="utf-8") if log.is_file() else "# Wiki Log\n"
        log.write_text(previous + f"- {rel_path}\n", encoding="utf-8")


def _create(store: TaskStore) -> dict:
    space = "a" * 32
    root = "b" * 32
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": [f"https://i.zte.com.cn/#/space/{space}/wiki/page/{root}/view"],
            "description": "给人看",
            "prompt": "",
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


def _workflow(store: TaskStore) -> InsightRunWorkflow:
    journal = RunJournal(store)
    return InsightRunWorkflow(
        store=store,
        journal=journal,
        compiler=WikiCompiler(journal, runner=_FakeRunner()),
        theme_keeper=ThemeKeeper(store, runner=HeuristicThemeRunner()),
        client_factory=lambda _owner: _FakeClient(),
        product_root=str(store.root),
        lineage_id="wf-wikiinsight-task",
    )


class TestInsightRunWorkflow:
    def test_stage_order_and_missing_anchor(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        wf = _workflow(store)
        assert wf.stage_keys() == (
            "load_context",
            "open_window",
            "discover_download",
            "compile_wiki",
            "theme_report",
            "advance_window",
        )
        with pytest.raises(InsightRunWorkflowError):
            wf.require_anchor("", "wf-wikiinsight-task")
        with pytest.raises(InsightRunWorkflowError):
            wf.require_anchor(str(tmp_path), "")

    @pytest.mark.asyncio
    async def test_success_writes_report_and_advances_window(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        result = await _workflow(store).run(summary["id"], trigger="manual")
        assert "token" not in str(result).lower()
        assert result["window_advanced"] is True
        assert result["report_path"]
        state = store.load_state(summary["id"])
        assert state["status"] == "idle"
        assert state["last_run_status"] == "success"
        assert state["window_start"] == state["last_success_started_at"]
        reports = list((tmp_path / summary["id"] / "reports").glob("*.md"))
        assert reports
        text = reports[0].read_text(encoding="utf-8")
        assert "给人看" in text
