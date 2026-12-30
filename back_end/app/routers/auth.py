"""
本地认证路由 — 进程内完成登录、登出与会话检查。
链路位置：前端 → /api/auth/* → 本路由 → AuthService（+ CredentialStore 落盘）。
裁剪范围：login/logout/check/me 四端点，不含 refresh。
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from back_end.app.auth.auth_service import AuthService
from back_end.app.icenter.credential_store import CredentialStore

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

    # MCP 校验通过后落盘（落盘失败不阻断登录）
    try:
        CredentialStore().save(body.userid, body.password)
    except Exception:
        logger.exception("CredentialStore.save failed userid=%s", body.userid)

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
    """退出登录：清除 Cookie，并删除本地登录凭证。"""
    logger.info("Auth logout")
    token = request.cookies.get("access_token")
    if token:
        try:
            userid = auth_svc.verify_token(token)
            CredentialStore().delete(userid)
        except Exception:
            # 解不出 userid / 删文件失败：仍清 cookie，不阻断 logout
            logger.debug("CredentialStore.delete skipped on logout", exc_info=True)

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
