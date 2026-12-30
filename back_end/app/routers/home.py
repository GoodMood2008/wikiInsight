"""
首页接口：骨架阶段返回固定占位卡片，任务卡片在后续业务阶段接入。
"""
from __future__ import annotations

import logging

from fastapi import APIRouter

from back_end.app.schemas.home_cards import HomeCardsResponse, build_home_card_items
from back_end.tools.logging_config import setup_logging

router = APIRouter()
setup_logging()
logger = logging.getLogger(__name__)


@router.get("/cards", response_model=HomeCardsResponse)
async def get_home_cards() -> HomeCardsResponse:
    """首页卡片：骨架阶段返回帮助手册占位，前端按固定顺序渲染。"""
    items = build_home_card_items()
    logger.info("home cards: total=%s", len(items))
    return HomeCardsResponse(
        items=items,
        total=len(items),
    )
