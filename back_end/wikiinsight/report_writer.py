"""
ReportWriter — 按日期落盘 reports/ 下 md 与 json。
链路位置：ThemeReportNode → 本类。
当前范围：承接同一次报告 loop 的主题，按磁盘上的 wiki / raw 写出叙述、摘要和链接。
不推进窗口，不另开第二次 loop。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from back_end.tools.file_utils import safe_read_text, safe_read_yaml, safe_write_text
from back_end.wikiinsight.task_store import TaskStore


class ReportWriter:
    """报告文件名主干与 runs/ 对齐。"""

    def __init__(self, store: Optional[TaskStore] = None) -> None:
        self._store = store or TaskStore()

    def write(
        self,
        task_id: str,
        run_name: str,
        *,
        window: Dict[str, Any],
        themes: List[str],
        prompt_used: str,
        leftover_pages: Optional[List[str]] = None,
        compiled_paths: Optional[List[str]] = None,
        last_error: Optional[str] = None,
        previous_themes: Optional[List[str]] = None,
    ) -> str:
        stem = run_name[:-4] if run_name.endswith(".yml") else run_name
        task_dir = self._store.dir_of(task_id)
        reports = task_dir / "reports"
        reports.mkdir(parents=True, exist_ok=True)
        leftover = list(leftover_pages or [])
        compiled = list(compiled_paths or [])
        pages = [self._page_brief(task_dir, rel) for rel in compiled]
        wiki_links = self._wiki_links(task_dir)
        sections = [self._section(theme, pages, task_dir) for theme in themes]
        theme_change = self._theme_change(previous_themes or [], themes)
        payload = {
            "window": window,
            "themes": themes,
            "theme_change": theme_change,
            "sections": sections,
            "links": [
                *[{"kind": "wiki", "path": item} for item in wiki_links],
                *[{"kind": "raw", "path": item["raw"], "url": item["url"], "title": item["title"]} for item in pages],
            ],
            "failures": leftover,
            "prompt_used": prompt_used,
            "last_error": last_error,
        }
        md_lines = [
            f"# {stem} 主题报告",
            "",
            f"- 窗口：[{window.get('start')}, {window.get('end')})",
            f"- 常驻 prompt：{prompt_used or '（空，已回退描述）'}",
            "",
            "## 主题对照",
            theme_change,
            "",
            "## 主题",
        ]
        if len(themes) < 3:
            md_lines.append("材料不足，本轮主题少于 3 个。")
        if not themes:
            md_lines.append("- （无）")
        for section in sections:
            md_lines.extend(
                [
                    f"### {section['theme']}",
                    section["summary"],
                    "",
                    "链接：",
                    *[f"- {link}" for link in section["links"]],
                    "",
                ]
            )
        if leftover:
            md_lines.extend(["## 遗留页", *[f"- {item}" for item in leftover], ""])
        if pages:
            md_lines.extend(["## 本轮编译"])
            for item in pages:
                md_lines.append(f"- {item['title']} · 原页面 {item['url'] or '—'} · raw `{item['raw']}`")
        md_rel = f"reports/{stem}.md"
        json_rel = f"reports/{stem}.json"
        safe_write_text(reports / f"{stem}.md", "\n".join(md_lines).rstrip() + "\n")
        safe_write_text(
            reports / f"{stem}.json",
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        )
        return md_rel

    def _page_brief(self, task_dir: Path, rel_path: str) -> Dict[str, str]:
        raw = Path(rel_path)
        content_path = task_dir / raw
        meta_path = content_path.parent / "meta.md"
        title = raw.parent.name
        url = ""
        if meta_path.is_file():
            meta = yaml.safe_load(safe_read_yaml(meta_path)) or {}
            if isinstance(meta, dict):
                title = str(meta.get("title") or title)
                url = str(meta.get("url") or "")
        snippet = ""
        if content_path.is_file():
            lines = [line.strip() for line in safe_read_text(content_path).splitlines() if line.strip()]
            body = [line for line in lines if not line.startswith("#") and not line.startswith(">")]
            snippet = " ".join(body[:3])[:240]
        return {"raw": rel_path.replace("\\", "/"), "title": title, "url": url, "snippet": snippet}

    def _wiki_links(self, task_dir: Path) -> List[str]:
        wiki = task_dir / "wiki"
        if not wiki.is_dir():
            return []
        links = []
        for path in sorted(wiki.rglob("*.md")):
            links.append(str(path.relative_to(task_dir)).replace("\\", "/"))
        return links

    def _section(self, theme: str, pages: List[Dict[str, str]], task_dir: Path) -> Dict[str, Any]:
        matched = [
            item
            for item in pages
            if theme in item["title"] or theme in item["snippet"] or theme in item["raw"]
        ]
        chosen = matched or pages
        if chosen:
            bits = []
            for item in chosen[:5]:
                piece = item["snippet"] or item["title"]
                bits.append(f"{item['title']}：{piece}" if piece else item["title"])
            summary = f"窗口内与「{theme}」相关的变化：" + "；".join(bits)
        else:
            excerpt = ""
            index = task_dir / "wiki" / "index.md"
            if index.is_file():
                excerpt = safe_read_text(index).strip().splitlines()[:6]
                excerpt = " ".join(line.strip() for line in excerpt if line.strip())[:240]
            summary = f"本轮没有直接命中「{theme}」的编译页。wiki 摘录：{excerpt or '（空）'}"
        links = [f"wiki `{path}`" for path in self._wiki_links(task_dir)[:8]]
        for item in chosen[:8]:
            links.append(f"raw `{item['raw']}`")
            if item["url"]:
                links.append(item["url"])
        return {"theme": theme, "summary": summary, "links": links}

    def _theme_change(self, previous: List[str], current: List[str]) -> str:
        if not previous:
            return "首轮主题：" + ("、".join(current) if current else "（无）")
        added = [item for item in current if item not in previous]
        removed = [item for item in previous if item not in current]
        kept = [item for item in current if item in previous]
        parts = []
        if kept:
            parts.append("保留 " + "、".join(kept))
        if added:
            parts.append("新增 " + "、".join(added))
        if removed:
            parts.append("去掉 " + "、".join(removed))
        return "；".join(parts) if parts else "主题未变"
