"""
本地认证路由 — 进程内完成登录、登出与会话检查。
链路位置：前端 → /api/auth/* → 本路由 → AuthService（+ CredentialDatabase 入库）。
裁剪范围：login/logout/check/me 四端点，不含 refresh。
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from back_end.app.auth.auth_service import AuthService
from back_end.wikiinsight.credential_database import get_credential_database
from back_end.wikiinsight.icenter_token_service import reset_token_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])
auth_svc = AuthService()


class LoginBody(BaseModel):
    userid: str
    password: str


@router.post("/login")
async def login(body: LoginBody, response: Response) -> Dict[str, Any]:
    """登录：验证 ZTE 凭证，签发 JWT Cookie；成功后加密缓存密码。"""
    logger.info("Auth login userid=%s", body.userid)
    ok, msg = await auth_svc.login(body.userid, body.password)
    if not ok:
        logger.warning("Auth login failed userid=%s: %s", body.userid, msg)
        raise HTTPException(status_code=401, detail=msg)

    # MCP 校验通过后写入凭据库（落盘失败不阻断登录）
    try:
        get_credential_database().save(body.userid, body.password)
        reset_token_service()
    except Exception:
        logger.exception("CredentialDatabase.save failed userid=%s", body.userid)

    access_token, refresh_token = auth_svc.create_tokens(body.userid)
    max_age = auth_svc.get_cookie_max_age()

    # 登录成功后写入 access_token / refresh_token Cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        samesite="lax",
        max_age=max_age,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        samesite="lax",
        max_age=max_age,
        path="/auth/refresh",
    )
    return {"userid": body.userid}


@router.post("/logout")
async def logout(request: Request, response: Response) -> Dict[str, Any]:
    """退出登录：只清网页 Cookie，库内下载凭据保留。"""
    logger.info("Auth logout")

    # 通过 Max-Age=0 清除登录 Cookie
    response.set_cookie(
        key="access_token",
        value="",
        httponly=True,
        samesite="lax",
        max_age=0,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value="",
        httponly=True,
        samesite="lax",
        max_age=0,
        path="/auth/refresh",
    )
    return {"success": True}


@router.get("/check")
async def auth_check(request: Request) -> Dict[str, Any]:
    """检查登录状态：验证失败返回 authenticated:false，不抛 401。"""
    token = request.cookies.get("access_token")
    if not token:
        return {"ok": False, "authenticated": False}
    try:
        userid = auth_svc.verify_token(token)
        return {"ok": True, "authenticated": True, "userid": userid}
    except HTTPException:
        return {"ok": False, "authenticated": False}


@router.get("/me")
async def auth_me(request: Request) -> Dict[str, Any]:
    """获取当前用户：验证失败抛 401。"""
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="未登录")
    userid = auth_svc.verify_token(token)
    return {"userid": userid}
