"""管理员路由：角色查询与名单记录。is_admin 只认 10041713，名单增减不改变管理员身份。"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, Request

from back_end.app.auth_user import get_authenticated_user_id, require_admin
from back_end.config.admin_config import AdminConfig, DEFAULT_ADMIN_ID

router = APIRouter(prefix="/wikiinsight/admin", tags=["admin"])


@router.get("/me")
async def get_my_role(request: Request) -> Dict[str, Any]:
    """获取当前用户是否为管理员，供前端 SettingModal 显示角色使用。"""
    user_id = await get_authenticated_user_id(request)
    is_admin = AdminConfig.is_admin(user_id)
    return {"user_id": user_id, "is_admin": is_admin, "role": "管理员" if is_admin else "普通用户"}


@router.get("/list")
async def list_admins(_: str = Depends(require_admin)) -> Dict[str, Any]:
    """列出所有管理员 ID，仅管理员可调用。"""
    ids = AdminConfig.list_admin_ids()
    return {"admin_ids": ids}


@router.post("/add")
async def add_admin(body: Dict[str, Any], _: str = Depends(require_admin)) -> Dict[str, Any]:
    """添加管理员，仅管理员可调用。请求体：{"user_id": "10041715"}"""
    user_id = str(body.get("user_id", "")).strip()
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id 不能为空")
    AdminConfig.add_admin(user_id)
    return {"success": True, "message": "管理员已添加", "admin_ids": AdminConfig.list_admin_ids()}


@router.delete("/remove")
async def remove_admin(body: Dict[str, Any], _: str = Depends(require_admin)) -> Dict[str, Any]:
    """删除管理员，仅管理员可调用，不能删除默认管理员。"""
    user_id = str(body.get("user_id", "")).strip()
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id 不能为空")
    if user_id == DEFAULT_ADMIN_ID:
        raise HTTPException(status_code=400, detail="不能删除默认管理员")
    AdminConfig.remove_admin(user_id)
    return {"success": True, "message": "管理员已删除", "admin_ids": AdminConfig.list_admin_ids()}
