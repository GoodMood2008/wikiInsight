"""GET /wikiinsight/home/cards 响应模型。骨架阶段只返回固定入口卡。"""
from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel


class HomeCardFixed(BaseModel):
    kind: Literal["manual"] = "manual"
    id: str = "manual"
    title: str = "帮助手册"
    href: str = "/manual"


HomeCardItem = HomeCardFixed


class HomeCardsResponse(BaseModel):
    items: List[HomeCardItem]
    total: int


def build_home_card_items() -> List[HomeCardItem]:
    """骨架阶段固定返回帮助手册。配置管理、任务卡、加号在业务阶段接入。"""
    return [HomeCardFixed()]
