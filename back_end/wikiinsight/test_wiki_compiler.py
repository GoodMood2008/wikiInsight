"""
test_wiki_compiler.py — 超限仍编译、compile_queue 续编、骨架文件。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.wiki_compiler import WikiCompiler


class _FakeRunner:
    def __init__(self) -> None:
        self.seen: list[str] = []

    async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
        self.seen.append(rel_path)
        wiki = Path(task_dir) / "wiki"
        wiki.mkdir(parents=True, exist_ok=True)
        (wiki / "index.md").write_text("# Knowledge Base Index\n", encoding="utf-8")
        log = wiki / "log.md"
        previous = log.read_text(encoding="utf-8") if log.is_file() else "# Wiki Log\n"
        log.write_text(previous + f"- {rel_path}\n", encoding="utf-8")


def _create(store: TaskStore) -> str:
    summary = store.create(
        "u1",
        {
            "name": "发布跟踪",
            "urls": ["https://i.zte.com.cn/#/space/abc"],
            "start_at": "2026-12-01T00:00:00+00:00",
            "schedule": {"mode": "daily_at", "daily_at": "09:00"},
        },
    )
    return summary["id"]


class TestWikiCompiler:
    @pytest.mark.asyncio
    async def test_resume_from_compiled_paths(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        task_id = _create(store)
        journal = RunJournal(store)
        run_name = journal.start_run(
            task_id,
            trigger="manual",
            run_started_at="2026-12-30T01:00:00+00:00",
            window_start="2026-12-01T00:00:00+00:00",
            window_end="2026-12-30T01:00:00+00:00",
        )
        queue = ["raw/s/p1/content.md", "raw/s/p2/content.md"]
        journal.update_progress(
            task_id,
            run_name,
            compile_queue=queue,
            compiled_paths=["raw/s/p1/content.md"],
        )
        runner = _FakeRunner()
        compiler = WikiCompiler(journal, runner=runner)
        compiled = await compiler.compile(
            task_id,
            store.dir_of(task_id),
            run_name,
            queue,
            "prompt",
            "u1",
        )
        assert runner.seen == ["raw/s/p2/content.md"]
        assert compiled == queue
        assert (store.dir_of(task_id) / "wiki" / "index.md").is_file()
        assert (store.dir_of(task_id) / "wiki" / "log.md").is_file()

    @pytest.mark.asyncio
    async def test_compile_fails_when_log_missing_page(self, tmp_path: Path) -> None:
        store = TaskStore(str(tmp_path))
        task_id = _create(store)
        journal = RunJournal(store)
        run_name = journal.start_run(
            task_id,
            trigger="manual",
            run_started_at="2026-12-30T01:00:00+00:00",
            window_start="2026-12-01T00:00:00+00:00",
            window_end="2026-12-30T01:00:00+00:00",
        )

        class _SilentRunner:
            async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
                wiki = Path(task_dir) / "wiki"
                wiki.mkdir(parents=True, exist_ok=True)
                (wiki / "index.md").write_text("# Knowledge Base Index\n", encoding="utf-8")
                (wiki / "log.md").write_text("# Wiki Log\n", encoding="utf-8")

        compiler = WikiCompiler(journal, runner=_SilentRunner())
        from back_end.wikiinsight.wiki_compiler import WikiCompilerError

        with pytest.raises(WikiCompilerError):
            await compiler.compile(
                task_id,
                store.dir_of(task_id),
                run_name,
                ["raw/s/p1/content.md"],
                "prompt",
                "u1",
            )
