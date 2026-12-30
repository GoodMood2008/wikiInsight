"""
WikiCompiler — 一轮一个内层 loop，按 compile_queue 逐页 ingest。
链路位置：CompileWikiNode / TaskRunner → 本类 → InsightLoopLoader。
当前范围：进度写入 compile_queue / compiled_paths；压缩后从磁盘续编。不改 llm-wiki 技能正文。
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Awaitable, Callable, List, Optional, Protocol

from back_end.tools.file_utils import safe_read_text, safe_write_text
from back_end.wikiinsight.insight_constants import LINEAGE_ID
from back_end.wikiinsight.insight_loop_loader import InsightLoopLoader
from back_end.wikiinsight.run_journal import RunJournal

logger = logging.getLogger(__name__)

PageRunner = Callable[[str], Awaitable[None]]


class CompilePageRunner(Protocol):
    async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
        ...


class LlmWikiCompileRunner:
    """默认 runner：同一任务本轮复用一个 loop 装配，按页调用。"""

    def __init__(self, owner_user_id: str, loader: Optional[InsightLoopLoader] = None) -> None:
        self._owner = owner_user_id
        self._loader = loader or InsightLoopLoader()
        self._agent = None
        self._task_dir: Optional[Path] = None

    async def compile_page(self, task_dir: Path, rel_path: str, system_prompt: str) -> None:
        from langchain_core.messages import HumanMessage

        from back_end.model.chat_llm import get_chat_llm

        if self._agent is None or self._task_dir != task_dir:
            model = get_chat_llm(work_id=self._owner)
            self._agent, _guard = self._loader.create_agent(
                model,
                task_dir=task_dir,
                system_prompt=system_prompt,
                session_id=f"compile-{task_dir.name}",
                task_key=f"compile-{task_dir.name}",
                product_root=str(task_dir),
                lineage_id=LINEAGE_ID,
                node_name="compile",
            )
            self._task_dir = task_dir
        kickoff = (
            "请按原版 llm-wiki 技能 ingest 当前这一页，不要处理队列中的其他页。\n"
            f"Raw 文件：{rel_path}\n"
            "Raw 链接必须指向该 content.md。写完后更新 wiki/index.md 与 wiki/log.md。\n"
            "禁止改 raw/ 原文，禁止 AskUser。"
        )
        await self._agent.ainvoke({"messages": [HumanMessage(content=kickoff)]})


class WikiCompilerError(RuntimeError):
    """编译产物核对失败。"""


class WikiCompiler:
    """宿主掌握队列，模型只 ingest 当前页。"""

    def __init__(
        self,
        journal: Optional[RunJournal] = None,
        runner: Optional[CompilePageRunner] = None,
    ) -> None:
        self._journal = journal or RunJournal()
        self._runner = runner

    def ensure_wiki_skeleton(self, task_dir: Path) -> None:
        wiki = Path(task_dir) / "wiki"
        wiki.mkdir(parents=True, exist_ok=True)
        index = wiki / "index.md"
        log = wiki / "log.md"
        if not index.exists():
            safe_write_text(index, "# Knowledge Base Index\n")
        if not log.exists():
            safe_write_text(log, "# Wiki Log\n")

    async def compile(
        self,
        task_id: str,
        task_dir: Path,
        run_name: str,
        queue: List[str],
        system_prompt: str,
        owner_user_id: str,
        is_canceled: Optional[Callable[[], bool]] = None,
    ) -> List[str]:
        self.ensure_wiki_skeleton(task_dir)
        record = self._journal.load_run(task_id, run_name)
        existing_queue = list(record.get("compile_queue") or [])
        compiled = list(record.get("compiled_paths") or [])
        if not existing_queue:
            existing_queue = list(queue)
            self._journal.update_progress(
                task_id,
                run_name,
                phase="compile",
                compile_queue=existing_queue,
                compiled_paths=compiled,
            )
        runner = self._runner or LlmWikiCompileRunner(owner_user_id)
        remaining = [p for p in existing_queue if p not in set(compiled)]
        canceled = is_canceled or (lambda: False)
        for rel in remaining:
            if canceled():
                from back_end.wikiinsight.insight_run_workflow import RunCanceledError

                raise RunCanceledError("本轮已停止")
            await runner.compile_page(Path(task_dir), rel, system_prompt)
            self._assert_ingested(Path(task_dir), rel)
            compiled.append(rel)
            progress = dict(self._journal.load_run(task_id, run_name).get("progress") or {})
            progress["compiled"] = len(compiled)
            self._journal.update_progress(
                task_id,
                run_name,
                phase="compile",
                progress=progress,
                compiled_paths=compiled,
            )
        return compiled

    def _assert_ingested(self, task_dir: Path, rel_path: str) -> None:
        log_path = Path(task_dir) / "wiki" / "log.md"
        if not log_path.is_file():
            raise WikiCompilerError(f"编译后缺少 wiki/log.md：{rel_path}")
        text = safe_read_text(log_path)
        needle = rel_path.replace("\\", "/")
        page_id = Path(rel_path).parent.name
        if needle not in text and page_id not in text:
            raise WikiCompilerError(f"编译未写入 wiki/log.md：{rel_path}")
