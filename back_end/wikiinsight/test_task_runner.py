"""
test_task_runner.py — 启动检测失败不写 runs/；成功推进窗口并写报告；超 50 页 partial。
"""
from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_runner import TaskRunner
from back_end.wikiinsight.task_start_guard import StartGuardError, TaskStartGuard
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.theme_keeper import HeuristicThemeRunner, ThemeKeeper
from back_end.wikiinsight.wiki_compiler import WikiCompiler


class _FakeClient:
    def __init__(self, child_count: int = 0) -> None:
        self.space = "a" * 32
        self.root = "b" * 32
        self.child_count = child_count

    async def get_page(self, space_id: str, page_id: str) -> dict:
        return {
            "title": f"页-{page_id[:4]}",
            "update_date": "2026-12-15T00:00:00+00:00",
            "parent_page_id": "",
            "markdown": "页面正文",
        }

    async def list_children(self, space_id: str, page_id: str) -> list:
        if page_id != self.root:
            return []
        items = []
        for i in range(self.child_count):
            items.append({"id": f"{i:032x}", "title": f"子页{i}"})
        return items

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


def _create(store: TaskStore, prompt: str = "只写发布") -> dict:
    space = "a" * 32
    root = "b" * 32
    return store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": [f"https://i.zte.com.cn/#/space/{space}/wiki/page/{root}/view"],
            "description": "给人看",
            "prompt": prompt,
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )


def _runner(store: TaskStore, child_count: int = 0) -> TaskRunner:
    journal = RunJournal(store)
    return TaskRunner(
        store=store,
        guard=TaskStartGuard(
            token_service=AsyncMock(get_token=AsyncMock(return_value="tok")),
            model_checker=lambda _uid: None,
        ),
        journal=journal,
        compiler=WikiCompiler(journal, runner=_FakeRunner()),
        theme_keeper=ThemeKeeper(store, runner=HeuristicThemeRunner()),
        client_factory=lambda _owner: _FakeClient(child_count),
    )


class TestTaskRunner:
    @pytest.mark.asyncio
    async def test_guard_failure_does_not_write_runs(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        guard = AsyncMock()
        guard.assert_can_start = AsyncMock(side_effect=StartGuardError("没有可用模型", 400))
        runner = TaskRunner(store=store, guard=guard)
        with pytest.raises(StartGuardError):
            await runner.start_background(summary["id"], "u1", "manual", True)
        runs = list((tmp_path / summary["id"] / "runs").glob("*.yml"))
        assert runs == []
        assert store.load_state(summary["id"])["status"] == "idle"

    @pytest.mark.asyncio
    async def test_execute_success_advances_window_and_writes_report(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store)
        result = await runner.execute(summary["id"], trigger="manual")
        assert "token" not in str(result).lower()
        task_dir = tmp_path / summary["id"]
        assert (task_dir / "raw" / ("a" * 32) / ("b" * 32) / "meta.md").is_file()
        assert (task_dir / "wiki" / "index.md").is_file()
        reports = list((task_dir / "reports").glob("*.md"))
        assert reports
        assert "只写发布" in reports[0].read_text(encoding="utf-8")
        state = store.load_state(summary["id"])
        assert state["status"] == "idle"
        assert state["last_run_status"] == "success"
        assert state["window_start"] == state["last_run_started_at"]
        assert state["window_start"] != "2026-12-01T00:00:00+00:00"

    @pytest.mark.asyncio
    async def test_second_success_uses_previous_start_as_window(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store)
        first = await runner.execute(summary["id"], trigger="manual")
        first_start = store.load_state(summary["id"])["window_start"]
        await runner.execute(summary["id"], trigger="manual")
        state = store.load_state(summary["id"])
        run_name = str(state["last_run_path"]).split("/", 1)[1]
        second = RunJournal(store).load_run(summary["id"], run_name)
        assert second["window"]["start"] == first_start
        assert first["run_started_at"] == first_start
        assert len(list((tmp_path / summary["id"] / "runs").glob("*.yml"))) == 2

    @pytest.mark.asyncio
    async def test_truncated_writes_report_without_advancing(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store, child_count=50)
        result = await runner.execute(summary["id"], trigger="manual")
        assert result["truncated"] is True
        state = store.load_state(summary["id"])
        assert state["status"] == "failed"
        assert state["last_run_status"] == "partial"
        assert state["window_start"] == "2026-12-01T00:00:00+00:00"
        reports = list((tmp_path / summary["id"] / "reports").glob("*.md"))
        assert reports
        assert "遗留" in reports[0].read_text(encoding="utf-8")

    @pytest.mark.asyncio
    async def test_failed_run_does_not_advance_window(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)

        class _BoomClient(_FakeClient):
            async def get_page(self, space_id: str, page_id: str) -> dict:
                raise RuntimeError("下载失败")

        journal = RunJournal(store)
        runner = TaskRunner(
            store=store,
            guard=TaskStartGuard(
                token_service=AsyncMock(get_token=AsyncMock(return_value="tok")),
                model_checker=lambda _uid: None,
            ),
            journal=journal,
            compiler=WikiCompiler(journal, runner=_FakeRunner()),
            theme_keeper=ThemeKeeper(store, runner=HeuristicThemeRunner()),
            client_factory=lambda _owner: _BoomClient(),
        )
        with pytest.raises(RuntimeError):
            await runner.execute(summary["id"], trigger="manual")
        state = store.load_state(summary["id"])
        assert state["window_start"] == "2026-12-01T00:00:00+00:00"
        assert state["status"] == "failed"
        assert list((tmp_path / summary["id"] / "runs").glob("*.yml"))

    @pytest.mark.asyncio
    async def test_prompt_change_is_used_in_next_report(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store, prompt="旧口径")
        runner = _runner(store)
        await runner.execute(summary["id"], trigger="manual")
        store.update(summary["id"], "10041713", {"prompt": "新口径"})
        await runner.execute(summary["id"], trigger="manual")
        latest = store.load_state(summary["id"])["latest_report_path"]
        text = (tmp_path / summary["id"] / latest).read_text(encoding="utf-8")
        assert "新口径" in text

    @pytest.mark.asyncio
    async def test_start_background_marks_running_before_return(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store)
        accepted = await runner.start_background(summary["id"], "u1", "manual", True)
        assert accepted["status"] == "running"
        assert store.load_state(summary["id"])["status"] == "running"
        handle = runner._run_tasks.get(summary["id"])
        if handle is not None:
            await handle

    @pytest.mark.asyncio
    async def test_theme_word_token_does_not_fail_success_run(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        summary = _create(store)
        runner = _runner(store)

        class _TokenTheme:
            async def identify(self, task_dir: Path, system_prompt: str, wiki_excerpt: str):
                return ["Token 刷新"]

        runner._theme_keeper = ThemeKeeper(store, runner=_TokenTheme())
        result = await runner.execute(summary["id"], trigger="manual")
        assert result["window_advanced"] is True
        assert store.load_state(summary["id"])["last_run_status"] == "success"
