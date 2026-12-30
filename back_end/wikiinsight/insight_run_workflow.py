"""
InsightRunWorkflow — 外层固定节点串起完整一轮。
链路位置：TaskRunner → 本类 ChainingWorkflow → 下载 / 编译 / 报告 / 推进窗口。
当前范围：LoadContext → OpenWindow → DiscoverDownload → CompileWiki → ThemeReport → AdvanceWindow。
启动检测在 workflow 之前。product_root 与 lineage 一次锚定。节点结果不含 token。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from langchain_agentx.loop.hook.registry import HookRegistry
from langchain_agentx.workflow.patterns.chaining import ChainingWorkflow
from langchain_agentx.workflow.patterns.specs import StageSpec

from back_end.wikiinsight.change_finder import ChangeFinder
from back_end.wikiinsight.icenter_page_client import ICenterPageClient
from back_end.wikiinsight.insight_constants import LINEAGE_ID
from back_end.wikiinsight.page_downloader import PageDownloader
from back_end.wikiinsight.report_writer import ReportWriter
from back_end.wikiinsight.run_context_loader import RunContext, RunContextLoader
from back_end.wikiinsight.run_journal import RunJournal
from back_end.wikiinsight.secret_payload_guard import SecretPayloadGuard
from back_end.wikiinsight.task_store import TaskStore
from back_end.wikiinsight.theme_keeper import ThemeKeeper
from back_end.wikiinsight.wiki_compiler import WikiCompiler
from back_end.wikiinsight.window_clock import TimeWindow, WindowClock

logger = logging.getLogger(__name__)

STAGE_KEYS = (
    "load_context",
    "open_window",
    "discover_download",
    "compile_wiki",
    "theme_report",
    "advance_window",
)


class InsightRunWorkflowError(RuntimeError):
    """外层 workflow 失败。"""


class RunCanceledError(RuntimeError):
    """用户停止本轮。"""


@dataclass
class RunBag:
    task_id: str
    trigger: str
    ctx: Optional[RunContext] = None
    run_started_at: str = ""
    window: Optional[TimeWindow] = None
    run_name: str = ""
    leftover_ids: List[str] = field(default_factory=list)
    truncated: bool = False
    written: List[str] = field(default_factory=list)
    compiled: List[str] = field(default_factory=list)
    themes: List[str] = field(default_factory=list)
    report_path: Optional[str] = None
    window_advanced: bool = False
    found_count: int = 0


class InsightRunWorkflow:
    """确定性外层；下载不进自由 loop。"""

    def __init__(
        self,
        store: Optional[TaskStore] = None,
        journal: Optional[RunJournal] = None,
        context_loader: Optional[RunContextLoader] = None,
        clock: Optional[WindowClock] = None,
        compiler: Optional[WikiCompiler] = None,
        theme_keeper: Optional[ThemeKeeper] = None,
        report_writer: Optional[ReportWriter] = None,
        client_factory: Optional[Callable[[str], Any]] = None,
        is_canceled: Optional[Callable[[], bool]] = None,
        run_holder: Optional[Dict[str, Any]] = None,
        product_root: Optional[str] = None,
        lineage_id: Optional[str] = None,
    ) -> None:
        self._store = store or TaskStore()
        self._journal = journal or RunJournal(self._store)
        self._context_loader = context_loader or RunContextLoader(self._store)
        self._clock = clock or WindowClock()
        self._compiler = compiler or WikiCompiler(self._journal)
        self._theme_keeper = theme_keeper or ThemeKeeper(self._store)
        self._report_writer = report_writer or ReportWriter(self._store)
        self._client_factory = client_factory or (lambda owner: ICenterPageClient(owner))
        self._is_canceled = is_canceled or (lambda: False)
        self._run_holder = run_holder if run_holder is not None else {}
        self._product_root = product_root
        self._lineage_id = lineage_id
        self.bag: Optional[RunBag] = None
        self._client: Any = None

    def require_anchor(self, product_root: Optional[str], lineage_id: Optional[str]) -> tuple[str, str]:
        root = str(product_root or "").strip()
        lineage = str(lineage_id or "").strip()
        if not root or not lineage:
            raise InsightRunWorkflowError("缺少 product_root 或 lineage_id")
        return root, lineage

    def stage_keys(self) -> tuple[str, ...]:
        return STAGE_KEYS

    async def run(self, task_id: str, trigger: str = "manual") -> Dict[str, Any]:
        task_dir = self._store.dir_of(task_id)
        root, lineage = self.require_anchor(
            self._product_root or str(task_dir),
            self._lineage_id or LINEAGE_ID,
        )
        self.bag = RunBag(task_id=task_id, trigger=trigger)
        self._client = None
        workflow = self._build_chaining(task_dir, root, lineage)
        try:
            await workflow.run({"messages": []})
        finally:
            if self._client is not None:
                close = getattr(self._client, "aclose", None)
                if close:
                    await close()
                self._client = None
        bag = self.bag
        result = {
            "task_id": task_id,
            "run_name": bag.run_name,
            "compiled": list(bag.compiled),
            "truncated": bag.truncated,
            "themes": list(bag.themes),
            "report_path": bag.report_path,
            "window_advanced": bag.window_advanced,
            "run_started_at": bag.run_started_at,
        }
        SecretPayloadGuard().assert_clean(result)
        return result

    def _build_chaining(self, task_dir: Path, product_root: str, lineage_id: str) -> ChainingWorkflow:
        repo_root = Path(__file__).resolve().parents[2]
        stages = [
            StageSpec(key="load_context", node=self._node_load_context, title="加载上下文", description="重读磁盘配置"),
            StageSpec(key="open_window", node=self._node_open_window, title="打开窗口", description="记录本轮窗口"),
            StageSpec(
                key="discover_download",
                node=self._node_discover_download,
                title="发现并下载",
                description="宿主客户端下载变化页",
            ),
            StageSpec(key="compile_wiki", node=self._node_compile_wiki, title="编译 wiki", description="逐页 ingest"),
            StageSpec(key="theme_report", node=self._node_theme_report, title="主题报告", description="一次 loop 写报告"),
            StageSpec(key="advance_window", node=self._node_advance_window, title="推进窗口", description="成功才推进"),
        ]
        return ChainingWorkflow(
            LINEAGE_ID,
            stages,
            HookRegistry(),
            title="WikiInsight 任务轮次",
            description="定时任务完整一轮",
            product_root=product_root,
            memory_lineage_id=lineage_id,
            workspace_root=str(repo_root),
            agent_home_segment=".langchain_agentx",
        )

    async def _node_load_context(self, _state: dict) -> dict:
        self._raise_if_canceled()
        self._capture_workflow_context()
        bag = self._bag()
        bag.ctx = self._context_loader.load(bag.task_id)
        return {}

    async def _node_open_window(self, _state: dict) -> dict:
        self._raise_if_canceled()
        bag = self._bag()
        ctx = self._require_ctx()
        bag.run_started_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        bag.window = self._clock.open_window(ctx.window_start, bag.run_started_at)
        bag.run_name = self._journal.start_run(
            bag.task_id,
            trigger=bag.trigger,
            run_started_at=bag.run_started_at,
            window_start=ctx.window_start,
            window_end=bag.run_started_at,
        )
        self._run_holder["run_name"] = bag.run_name
        self._journal.heartbeat(bag.task_id, bag.run_name, phase="open_window")
        return {}

    async def _node_discover_download(self, _state: dict) -> dict:
        self._raise_if_canceled()
        bag = self._bag()
        ctx = self._require_ctx()
        window = self._require_window()
        self._journal.heartbeat(bag.task_id, bag.run_name, phase="download")
        self._client = self._client_factory(ctx.owner_user_id)
        finder = ChangeFinder(self._client, clock=self._clock, is_canceled=self._is_canceled)
        found = await finder.find(ctx.urls, window)
        bag.truncated = found.truncated
        bag.leftover_ids = [p.page_id for p in found.leftover]
        bag.found_count = len(found.changed) + len(found.leftover)
        self._journal.update_progress(
            bag.task_id,
            bag.run_name,
            phase="download",
            progress={
                "found": bag.found_count,
                "downloaded": 0,
                "compiled": 0,
                "failed": 0,
            },
            leftover_pages=bag.leftover_ids,
        )
        downloader = PageDownloader(
            self._client,
            heartbeat=lambda: self._journal.heartbeat(bag.task_id, bag.run_name, phase="download"),
            is_canceled=self._is_canceled,
        )
        bag.written = await downloader.download(
            self._store.dir_of(bag.task_id),
            found.pages,
            found.changed,
        )
        self._journal.update_progress(
            bag.task_id,
            bag.run_name,
            phase="compile",
            progress={
                "found": bag.found_count,
                "downloaded": len(bag.written),
                "compiled": 0,
                "failed": 0,
            },
            compile_queue=bag.written,
        )
        return {}

    async def _node_compile_wiki(self, _state: dict) -> dict:
        self._raise_if_canceled()
        bag = self._bag()
        ctx = self._require_ctx()
        self._journal.heartbeat(bag.task_id, bag.run_name, phase="compile")
        prompt = ctx.system_instruction(bag.run_started_at)
        bag.compiled = await self._compiler.compile(
            bag.task_id,
            self._store.dir_of(bag.task_id),
            bag.run_name,
            bag.written,
            prompt,
            ctx.owner_user_id,
            is_canceled=self._is_canceled,
        )
        return {}

    async def _node_theme_report(self, _state: dict) -> dict:
        self._raise_if_canceled()
        bag = self._bag()
        ctx = self._require_ctx()
        self._journal.heartbeat(bag.task_id, bag.run_name, phase="report")
        prompt_used = ctx.effective_prompt
        system_prompt = (
            ctx.system_instruction(bag.run_started_at)
            + "\n只读 wiki/，不要改 raw/。本轮只写主题和报告。"
        )
        previous_themes = list(self._store.load_state(bag.task_id).get("themes") or [])
        bag.themes = await self._theme_keeper.update_themes(
            bag.task_id,
            system_prompt,
            ctx.owner_user_id,
        )
        window = {
            "start": ctx.window_start,
            "end": bag.run_started_at,
        }
        bag.report_path = self._report_writer.write(
            bag.task_id,
            bag.run_name,
            window=window,
            themes=bag.themes,
            prompt_used=prompt_used,
            leftover_pages=bag.leftover_ids,
            compiled_paths=bag.compiled,
            previous_themes=previous_themes,
        )
        return {}

    async def _node_advance_window(self, _state: dict) -> dict:
        self._raise_if_canceled()
        bag = self._bag()
        if bag.truncated:
            self._journal.close_run(
                bag.task_id,
                bag.run_name,
                status="partial",
                dashboard_status="failed",
                last_run_status="partial",
                last_error=f"变化页超过上限，遗留 {len(bag.leftover_ids)} 页",
                window_advanced=False,
                report_path=bag.report_path,
            )
            bag.window_advanced = False
            return {}
        next_start = self._clock.advance(bag.run_started_at)
        self._journal.close_run(
            bag.task_id,
            bag.run_name,
            status="success",
            dashboard_status="idle",
            last_run_status="success",
            window_advanced=True,
            report_path=bag.report_path,
            window_start=next_start,
        )
        bag.window_advanced = True
        return {}

    def _bag(self) -> RunBag:
        if self.bag is None:
            raise InsightRunWorkflowError("workflow 尚未开始")
        return self.bag

    def _require_ctx(self) -> RunContext:
        ctx = self._bag().ctx
        if ctx is None:
            raise InsightRunWorkflowError("尚未加载上下文")
        return ctx

    def _require_window(self) -> TimeWindow:
        window = self._bag().window
        if window is None:
            raise InsightRunWorkflowError("尚未打开窗口")
        return window

    def _raise_if_canceled(self) -> None:
        if self._is_canceled():
            raise RunCanceledError("本轮已停止")

    def _capture_workflow_context(self) -> None:
        try:
            from langchain_agentx.loop.run_context import get_run_context

            ctx = get_run_context()
        except Exception:
            ctx = None
        if ctx is not None:
            self._run_holder["wf_ctx"] = ctx
