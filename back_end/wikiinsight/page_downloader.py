"""
PageDownloader — 维护 raw/ 目录与 meta.md，窗口内变化页写 content.md。
链路位置：DiscoverDownload → 本类 → ICenterPageClient。
当前范围：页目录用 space_id/page_id，生成后不改名。不编译文章。
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterable, List, Optional

import yaml

from back_end.tools.file_utils import safe_write_text
from back_end.wikiinsight.change_finder import PageSnapshot
from back_end.wikiinsight.icenter_page_client import ICenterPageClient


class PageDownloader:
    """下载层就是 raw/。"""

    def __init__(
        self,
        client: ICenterPageClient,
        heartbeat: Optional[Callable[[], None]] = None,
        is_canceled: Optional[Callable[[], bool]] = None,
    ) -> None:
        self._client = client
        self._heartbeat = heartbeat
        self._is_canceled = is_canceled or (lambda: False)

    def page_dir(self, task_dir: Path, page: PageSnapshot) -> Path:
        return Path(task_dir) / "raw" / page.space_id / page.page_id

    def content_relpath(self, page: PageSnapshot) -> str:
        return f"raw/{page.space_id}/{page.page_id}/content.md"

    async def download(
        self,
        task_dir: Path,
        pages: Iterable[PageSnapshot],
        changed: Iterable[PageSnapshot],
    ) -> List[str]:
        changed_ids = {p.page_id for p in changed}
        written: List[str] = []
        for page in pages:
            if self._is_canceled():
                from back_end.wikiinsight.insight_run_workflow import RunCanceledError

                raise RunCanceledError("本轮已停止")
            dest = self.page_dir(task_dir, page)
            dest.mkdir(parents=True, exist_ok=True)
            fetch_status = "changed" if page.page_id in changed_ids else "skipped"
            has_content = (dest / "content.md").is_file()
            if page.page_id in changed_ids:
                detail = await self._client.get_page(page.space_id, page.page_id)
                markdown = str(detail.get("markdown") or "")
                header = (
                    f"# {page.title}\n\n"
                    f"> Source: {page.url}\n"
                    f"> Collected: {page.update_date or 'Unknown'}\n"
                    f"> Published: {page.update_date or 'Unknown'}\n\n"
                )
                safe_write_text(dest / "content.md", header + markdown)
                fetch_status = "ok"
                has_content = True
                written.append(self.content_relpath(page))
                if self._heartbeat:
                    self._heartbeat()
            self._write_meta(dest / "meta.md", page, fetch_status, has_content)
        return written

    def _write_meta(
        self,
        path: Path,
        page: PageSnapshot,
        fetch_status: str,
        has_content: bool,
    ) -> None:
        payload = {
            "page_id": page.page_id,
            "space_id": page.space_id,
            "title": page.title,
            "url": page.url,
            "parent_page_id": page.parent_page_id,
            "source_update_date": page.update_date,
            "fetch_status": fetch_status,
            "has_content": has_content,
        }
        text = yaml.safe_dump(payload, allow_unicode=True, sort_keys=False)
        safe_write_text(path, text)
