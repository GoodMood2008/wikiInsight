"""
首页接口：按登录态返回有序卡片。
链路位置：前端首页 → GET /wikiinsight/home/cards → HomeCardService。
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Request

from back_end.app.auth_user import get_optional_user_id
from back_end.app.schemas.home_cards import HomeCardsResponse
from back_end.tools.logging_config import setup_logging
from back_end.wikiinsight.home_card_service import HomeCardService

router = APIRouter()
setup_logging()
logger = logging.getLogger(__name__)


@router.get("/cards", response_model=HomeCardsResponse)
async def get_home_cards(request: Request) -> HomeCardsResponse:
    """未登录只返回手册；已登录返回全部任务；配置卡与加号仅管理员。"""
    user_id = await get_optional_user_id(request)
    items = HomeCardService().list_cards(user_id)
    logger.info("home cards: user=%s total=%s", user_id or "-", len(items))
    return HomeCardsResponse(items=items, total=len(items))
