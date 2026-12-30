"""
html_markdown.py — 无第三方依赖的 HTML 转 Markdown 兜底。
链路位置：ICenterPageClient 在远端 html2markdown 失败时调用本类。
"""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from typing import List


class _HtmlToMarkdownParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._parts: List[str] = []
        self._skip = 0
        self._href: str | None = None
        self._list_stack: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in {"script", "style"}:
            self._skip += 1
            return
        if self._skip:
            return
        attrs_d = {k.lower(): v for k, v in attrs}
        if tag in {"p", "div", "section", "article", "tr"}:
            self._parts.append("\n")
        elif tag in {"br"}:
            self._parts.append("\n")
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(tag[1])
            self._parts.append("\n" + "#" * level + " ")
        elif tag in {"li"}:
            bullet = "- " if (self._list_stack[-1:] or ["ul"])[-1] == "ul" else "1. "
            self._parts.append("\n" + bullet)
        elif tag in {"ul", "ol"}:
            self._list_stack.append(tag)
            self._parts.append("\n")
        elif tag == "a":
            self._href = attrs_d.get("href")
            self._parts.append("[")
        elif tag in {"strong", "b"}:
            self._parts.append("**")
        elif tag in {"em", "i"}:
            self._parts.append("*")
        elif tag == "code":
            self._parts.append("`")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1
            return
        if self._skip:
            return
        if tag == "a":
            href = self._href or ""
            self._parts.append(f"]({href})")
            self._href = None
        elif tag in {"strong", "b"}:
            self._parts.append("**")
        elif tag in {"em", "i"}:
            self._parts.append("*")
        elif tag == "code":
            self._parts.append("`")
        elif tag in {"ul", "ol"} and self._list_stack:
            self._list_stack.pop()
            self._parts.append("\n")
        elif tag in {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self._parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip:
            return
        self._parts.append(data)

    def text(self) -> str:
        raw = html.unescape("".join(self._parts))
        raw = re.sub(r"\n{3,}", "\n\n", raw)
        return raw.strip() + ("\n" if raw.strip() else "")


class HtmlMarkdownConverter:
    """把页面 HTML 转成 Markdown；空输入返回空串。"""

    def convert(self, html_content: str) -> str:
        if not html_content:
            return ""
        parser = _HtmlToMarkdownParser()
        parser.feed(html_content)
        parser.close()
        return parser.text()
