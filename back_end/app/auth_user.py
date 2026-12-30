"""
从 Request 解析当前登录用户 ID：验证 access_token Cookie 中的 JWT。
供 admin、init、llm-config 等路由复用。
"""
from __future__ import annotations

from fastapi import HTTPException, Request

from back_end.app.auth.auth_service import AuthService
from back_end.config.admin_config import AdminConfig

_auth_svc = AuthService()


async def get_authenticated_user_id(request: Request) -> str:
    """已登录则返回 user_id，否则抛出 401。"""
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    return _auth_svc.verify_token(token)


async def get_optional_user_id(request: Request) -> str | None:
    """有有效 Cookie 则返回 user_id，否则返回 None。首页卡片用。"""
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        return _auth_svc.verify_token(token)
    except HTTPException:
        return None


async def require_admin(request: Request) -> str:
    """管理员校验通过则返回 user_id，否则 401/403。"""
    user_id = await get_authenticated_user_id(request)
    if not AdminConfig.is_admin(user_id):
        raise HTTPException(status_code=403, detail="只有管理员可以执行此操作")
    return user_id
