"""
ChangeFinder — 按地址子树比对源更新时间，列出窗口内变化页。
链路位置：DiscoverDownload → 本类 → ICenterPageClient。
当前范围：递归子树；超过 50 页只保留前 50，并记下遗留。不写 wiki。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set

from back_end.wikiinsight.icenter_page_client import ICenterPageClient
from back_end.wikiinsight.icenter_url import IcenterUrlParser
from back_end.wikiinsight.insight_constants import CHANGE_PAGE_LIMIT
from back_end.wikiinsight.window_clock import TimeWindow, WindowClock


@dataclass
class PageSnapshot:
    space_id: str
    page_id: str
    title: str
    update_date: str
    parent_page_id: str
    url: str
    changed: bool = False


@dataclass
class ChangeFindResult:
    pages: List[PageSnapshot] = field(default_factory=list)
    changed: List[PageSnapshot] = field(default_factory=list)
    leftover: List[PageSnapshot] = field(default_factory=list)
    truncated: bool = False


class ChangeFinder:
    """确定性发现变化页。"""

    def __init__(
        self,
        client: ICenterPageClient,
        parser: Optional[IcenterUrlParser] = None,
        clock: Optional[WindowClock] = None,
        limit: int = CHANGE_PAGE_LIMIT,
        is_canceled: Optional[Callable[[], bool]] = None,
    ) -> None:
        self._client = client
        self._parser = parser or IcenterUrlParser()
        self._clock = clock or WindowClock()
        self._limit = limit
        self._is_canceled = is_canceled or (lambda: False)

    async def find(self, urls: List[str], window: TimeWindow) -> ChangeFindResult:
        seen: Set[str] = set()
        pages: List[PageSnapshot] = []
        for url in urls:
            ref = self._parser.parse(url)
            await self._walk(ref.space_id, ref.page_id, "", url, window, seen, pages)
        changed = [p for p in pages if p.changed]
        leftover: List[PageSnapshot] = []
        truncated = False
        if len(changed) > self._limit:
            leftover = changed[self._limit :]
            changed = changed[: self._limit]
            truncated = True
            changed_ids = {p.page_id for p in changed}
            for page in pages:
                page.changed = page.page_id in changed_ids
        return ChangeFindResult(
            pages=pages,
            changed=changed,
            leftover=leftover,
            truncated=truncated,
        )

    async def _walk(
        self,
        space_id: str,
        page_id: str,
        parent_id: str,
        url: str,
        window: TimeWindow,
        seen: Set[str],
        pages: List[PageSnapshot],
    ) -> None:
        key = f"{space_id}:{page_id}"
        if key in seen:
            return
        if self._is_canceled():
            from back_end.wikiinsight.insight_run_workflow import RunCanceledError

            raise RunCanceledError("本轮已停止")
        seen.add(key)
        detail = await self._client.get_page(space_id, page_id)
        snapshot = PageSnapshot(
            space_id=space_id,
            page_id=page_id,
            title=str(detail.get("title") or page_id),
            update_date=str(detail.get("update_date") or ""),
            parent_page_id=parent_id or str(detail.get("parent_page_id") or ""),
            url=url,
            changed=self._clock.in_window(str(detail.get("update_date") or ""), window),
        )
        pages.append(snapshot)
        children = await self._client.list_children(space_id, page_id)
        for child in children:
            child_id = str(child.get("id") or child.get("contentId") or "").strip()
            if not child_id:
                continue
            child_url = (
                f"https://i.zte.com.cn/index/ispace/#/space/{space_id}/wiki/page/{child_id}/view"
            )
            await self._walk(space_id, child_id, page_id, child_url, window, seen, pages)
