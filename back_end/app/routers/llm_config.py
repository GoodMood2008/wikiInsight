"""
本地模型配置路由 — 设置页 CRUD 与默认模型。
链路位置：前端 → /api/llm-config/* → 本路由 → ChatLLMConfigManager。
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from back_end.app.auth_user import get_authenticated_user_id
from back_end.model.chat_llm_config_manager import get_chat_llm_config_manager
from back_end.tools.logging_config import setup_logging


class DefaultModelBody(BaseModel):
    model_name_alpha: str


class ModelConfigBody(BaseModel):
    model_name_alpha: str
    model_name: str
    base_url: str
    open_api_key: str
    scope: str
    context_window: int = 128000
    max_output_tokens: int = 8000
    use_proxy: bool = False
    # POST：None→True；PUT：None→保留原值（设计 87 §04）
    thinking_enabled: bool | None = None


class TestModelBody(BaseModel):
    model_name_alpha: str
    timeout: int = 10


router = APIRouter(prefix="/api/llm-config", tags=["local-llm-config"])
manager = get_chat_llm_config_manager()
setup_logging()
logger = logging.getLogger(__name__)


@router.get("/user-models")
async def user_models(request: Request) -> Any:
    user_id = await get_authenticated_user_id(request)
    try:
        logger.info("LLM config list user models user_id=%s", user_id)
        dto = manager.list_user_models(user_id)
    except ValueError as e:
        # 按前端交互需要：无模型时返回空列表（200），引导用户创建
        msg = str(e)
        if "没有任何可用模型配置" in msg or "请先创建模型" in msg:
            logger.info("LLM config list user models empty user_id=%s", user_id)
            return {
                "user_id": user_id,
                "default_model_name_alpha": "",
                "model_config_list": [],
                "need_create": True,
            }
        logger.warning("LLM config list user models failed user_id=%s err=%s", user_id, e)
        raise HTTPException(status_code=400, detail=msg) from e
    return {
        "user_id": dto.user_id,
        "default_model_name_alpha": dto.default_model_name_alpha,
        "model_config_list": [
            {
                "create_user_id": x.create_user_id,
                "model_name_alpha": x.model_name_alpha,
                "base_url": x.base_url,
                "model_name": x.model_name,
                "open_api_key": x.open_api_key,
                "scope": x.scope,
                "is_fix": x.is_fix,
                "is_default": x.is_default,
                "context_window": x.context_window,
                "max_output_tokens": x.max_output_tokens,
                "use_proxy": x.use_proxy,
                "thinking_enabled": bool(x.thinking_enabled),
            }
            for x in dto.model_config_list
        ],
        "need_create": False,
    }


@router.post("/default-model")
async def set_default_model(request: Request, body: DefaultModelBody) -> Any:
    user_id = await get_authenticated_user_id(request)
    try:
        logger.info("LLM config set default model user_id=%s model=%s", user_id, body.model_name_alpha)
        manager.set_default_model(user_id, body.model_name_alpha)
    except ValueError as e:
        logger.warning("LLM config set default failed user_id=%s err=%s", user_id, e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"success": True}


@router.post("/model-config")
async def create_model_config(request: Request, body: ModelConfigBody) -> Any:
    user_id = await get_authenticated_user_id(request)
    try:
        logger.info("LLM config create model user_id=%s name=%s scope=%s", user_id, body.model_name_alpha, body.scope)
        manager.create_model_config(user_id, body.model_dump())
    except ValueError as e:
        logger.warning("LLM config create model failed user_id=%s err=%s", user_id, e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"success": True}


@router.put("/model-config")
async def update_model_config(request: Request, body: ModelConfigBody) -> Any:
    user_id = await get_authenticated_user_id(request)
    try:
        logger.info("LLM config update model user_id=%s name=%s scope=%s", user_id, body.model_name_alpha, body.scope)
        manager.update_model_config(user_id, body.model_dump())
    except ValueError as e:
        logger.warning("LLM config update model failed user_id=%s err=%s", user_id, e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"success": True}


@router.delete("/model-config")
async def delete_model_config(request: Request, body: DefaultModelBody) -> Any:
    user_id = await get_authenticated_user_id(request)
    try:
        logger.info("LLM config delete model user_id=%s name=%s", user_id, body.model_name_alpha)
        manager.delete_model_config(user_id, body.model_name_alpha)
    except ValueError as e:
        logger.warning("LLM config delete model failed user_id=%s err=%s", user_id, e)
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"success": True}


@router.post("/test-model")
async def test_model(request: Request, body: TestModelBody) -> Any:
    user_id = await get_authenticated_user_id(request)

    # 延迟导入，避免测试环境缺少依赖导致模块导入失败
    from back_end.model.chat_llm import test_chat_llm

    logger.info("LLM config test model user_id=%s name=%s timeout=%s", user_id, body.model_name_alpha, body.timeout)
    ok, detail = test_chat_llm(user_id=user_id, model_name_alpha=body.model_name_alpha, timeout=body.timeout)
    if ok:
        logger.info("LLM config test model OK user_id=%s name=%s", user_id, body.model_name_alpha)
    else:
        logger.warning("LLM config test model FAILED user_id=%s name=%s detail=%s", user_id, body.model_name_alpha, detail)
    return {"success": ok, "detail": detail}

