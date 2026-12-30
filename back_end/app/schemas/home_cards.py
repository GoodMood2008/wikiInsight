"""GET /wikiinsight/home/cards 响应模型。按登录态返回手册、配置、任务与加号。"""
from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel


class HomeCardItem(BaseModel):
    kind: Literal["manual", "config", "task", "add"]
    id: str
    title: str
    href: Optional[str] = None
    action: Optional[str] = None
    status: Optional[str] = None
    schedule_enabled: Optional[bool] = None
    last_run_started_at: Optional[str] = None
    latest_report_path: Optional[str] = None


class HomeCardsResponse(BaseModel):
    items: List[HomeCardItem]
    total: int
