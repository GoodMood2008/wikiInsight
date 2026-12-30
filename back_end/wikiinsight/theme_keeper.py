"""
ThemeKeeper — 报告 loop 内识别或修订主题并回写 state.yml。
链路位置：ThemeReportNode → 本类。
当前范围：读 wiki、本轮变化、最近主题和常驻 prompt。材料不足 3 个时允许少于 3。不下载页面。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from back_end.tools.file_utils import safe_read_text
from back_end.wikiinsight.task_store import TaskStore


class ThemeRunner(Protocol):
    async def identify(self, task_dir: Path, system_prompt: str, wiki_excerpt: str) -> List[str]:
        ...


class HeuristicThemeRunner:
    """无模型注入时，从 wiki 标题和描述抽出主题，最多 5 条。"""

    async def identify(self, task_dir: Path, system_prompt: str, wiki_excerpt: str) -> List[str]:
        titles: List[str] = []
        index = Path(task_dir) / "wiki" / "index.md"
        if index.is_file():
            for line in safe_read_text(index).splitlines():
                text = line.strip().lstrip("#").strip()
                if text and text not in {"Knowledge Base Index"}:
                    titles.append(text[:40])
        for line in wiki_excerpt.splitlines():
            if line.startswith("#"):
                titles.append(line.lstrip("#").strip()[:40])
        uniq: List[str] = []
        for item in titles:
            if item and item not in uniq:
                uniq.append(item)
        return uniq[:5]


class LlmThemeRunner:
    """默认走同一次报告 loop。"""

    def __init__(self, owner_user_id: str) -> None:
        self._owner = owner_user_id

    async def identify(self, task_dir: Path, system_prompt: str, wiki_excerpt: str) -> List[str]:
        from langchain_core.messages import HumanMessage

        from back_end.model.chat_llm import get_chat_llm
        from back_end.wikiinsight.insight_constants import LINEAGE_ID
        from back_end.wikiinsight.insight_loop_loader import InsightLoopLoader

        model = get_chat_llm(work_id=self._owner)
        loader = InsightLoopLoader()
        agent, _guard = loader.create_agent(
            model,
            task_dir=task_dir,
            system_prompt=system_prompt,
            session_id=f"report-{task_dir.name}",
            task_key=f"report-{task_dir.name}",
            product_root=str(task_dir),
            lineage_id=LINEAGE_ID,
            node_name="report",
        )
        kickoff = (
            "只读 wiki/，不要改 raw/，不要写任何文件。根据 wiki、本轮变化和常驻 prompt，"
            "给出最多 5 个主题，每行一个。材料不足 3 个时按实际数量给出，不要编造。\n"
            f"wiki 摘录：\n{wiki_excerpt[:4000]}"
        )
        result = await agent.ainvoke({"messages": [HumanMessage(content=kickoff)]})
        text = _last_text(result)
        themes = [line.strip(" -*\t") for line in text.splitlines() if line.strip()]
        themes = [t for t in themes if t][:5]
        if not themes:
            themes = await HeuristicThemeRunner().identify(task_dir, system_prompt, wiki_excerpt)
        return themes[:5]


def _last_text(result: Any) -> str:
    messages = result.get("messages") if isinstance(result, dict) else None
    if not messages:
        return str(result)
    last = messages[-1]
    return str(getattr(last, "content", last))


class ThemeKeeper:
    """主题写入 state.yml，供下一轮对照。"""

    def __init__(
        self,
        store: Optional[TaskStore] = None,
        runner: Optional[ThemeRunner] = None,
    ) -> None:
        self._store = store or TaskStore()
        self._runner = runner

    def wiki_excerpt(self, task_dir: Path) -> str:
        wiki = Path(task_dir) / "wiki"
        parts: List[str] = []
        for name in ("index.md", "log.md"):
            path = wiki / name
            if path.is_file():
                parts.append(safe_read_text(path)[:2000])
        return "\n".join(parts)

    async def update_themes(
        self,
        task_id: str,
        system_prompt: str,
        owner_user_id: str,
    ) -> List[str]:
        task_dir = self._store.dir_of(task_id)
        excerpt = self.wiki_excerpt(task_dir)
        runner = self._runner or LlmThemeRunner(owner_user_id)
        themes = await runner.identify(task_dir, system_prompt, excerpt)
        cleaned: List[str] = []
        for item in themes:
            text = str(item).strip()
            if text and text not in cleaned:
                cleaned.append(text)
        themes = cleaned[:5]
        state = self._store.load_state(task_id)
        state["themes"] = themes
        self._store.write_state(task_id, state)
        return themes
