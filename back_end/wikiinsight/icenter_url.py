"""
icenter_url.py — 从 iCenter 页面 URL 解析 space_id 与 page_id。
链路位置：ChangeFinder → 本模块。
"""
from __future__ import annotations

import re
from dataclasses import dataclass


class IcenterUrlParseError(ValueError):
    """无法解析 spaceId / pageId。"""


@dataclass(frozen=True)
class IcenterPageRef:
    space_id: str
    page_id: str
    url: str


class IcenterUrlParser:
    """支持 /space/ 与 /shared/ 两种 wiki 页面地址。"""

    _PATTERN = re.compile(
        r"/(?:space|shared)/([a-f0-9]+)/wiki/page/([a-f0-9]+)",
        re.IGNORECASE,
    )

    def parse(self, url: str) -> IcenterPageRef:
        text = (url or "").strip()
        if not text:
            raise IcenterUrlParseError("URL 为空")
        match = self._PATTERN.search(text)
        if not match:
            raise IcenterUrlParseError(f"无法解析 iCenter 地址: {text[:120]}")
        return IcenterPageRef(
            space_id=match.group(1).lower(),
            page_id=match.group(2).lower(),
            url=text,
        )
