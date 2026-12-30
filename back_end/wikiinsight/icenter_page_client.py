"""
ICenterPageClient — 宿主 HTTP 客户端：列子树、读页面、转 Markdown。
链路位置：ChangeFinder / PageDownloader → 本类 → ICenterTokenService。
当前范围：内部取 token，过期重登后重试一次。workflow 看不到 token。不调用 Skill 脚本。
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

import httpx

from back_end.wikiinsight.html_markdown import HtmlMarkdownConverter
from back_end.wikiinsight.icenter_token_service import (
    ICenterTokenService,
    TokenLoginError,
    get_token_service,
)

logger = logging.getLogger(__name__)

ICENTER_API_BASE = "https://icenterapi.zte.com.cn"
_AUTH_MARKERS = ("token", "auth", "unauthorized", "未登录", "过期", "认证", "0002", "401", "403")


class ICenterPageError(RuntimeError):
    """页面请求最终失败。"""


class ICenterPageClient:
    """对业务层只返回成功结果或失败原因。"""

    def __init__(
        self,
        user_id: str,
        token_service: Optional[ICenterTokenService] = None,
        http: Optional[httpx.AsyncClient] = None,
        converter: Optional[HtmlMarkdownConverter] = None,
        base_url: str = ICENTER_API_BASE,
    ) -> None:
        self._user_id = (user_id or "").strip()
        self._tokens = token_service or get_token_service()
        self._http = http
        self._owns_http = http is None
        self._converter = converter or HtmlMarkdownConverter()
        self._base = base_url.rstrip("/")

    async def aclose(self) -> None:
        if self._owns_http and self._http is not None:
            await self._http.aclose()
            self._http = None

    async def list_children(self, space_id: str, page_id: str) -> list[Dict[str, Any]]:
        ts = int(time.time() * 1000)
        path = (
            "/zte-rd-icenter-contents/content/subtree/"
            f"?contentId={page_id}&spaceId={space_id}&hasDepth=false"
            f"&environmentType=browser&v={ts}"
        )
        data = await self._request_json("GET", path)
        body = data.get("bo") or []
        if isinstance(body, dict):
            body = body.get("children") or body.get("list") or []
        if not isinstance(body, list):
            return []
        return [item for item in body if isinstance(item, dict)]

    async def get_page(self, space_id: str, page_id: str) -> Dict[str, Any]:
        path = (
            f"/zte-rd-icenter-contents/content/{page_id}"
            f"?spaceId={space_id}&environmentType=browser"
        )
        data = await self._request_json("GET", path)
        bo = data.get("bo") or {}
        if not isinstance(bo, dict):
            raise ICenterPageError("页面内容为空")
        html_content = str(bo.get("contentBody") or "")
        markdown = await self._to_markdown(html_content)
        return {
            "page_id": page_id,
            "space_id": space_id,
            "title": str(bo.get("title") or page_id),
            "update_date": str(bo.get("updateDate") or bo.get("currentVersion") or ""),
            "create_date": str(bo.get("createDate") or ""),
            "parent_page_id": str(bo.get("parentId") or bo.get("parent_id") or ""),
            "html": html_content,
            "markdown": markdown,
        }

    async def _to_markdown(self, html_content: str) -> str:
        if not html_content:
            return ""
        try:
            data = await self._request_json(
                "POST",
                "/zte-rdcloud-space-wconvert/html2markdown?environmentType=browser",
                json_body={"content": html_content},
            )
            converted = data.get("bo")
            if isinstance(converted, str) and converted.strip():
                return converted
        except ICenterPageError:
            logger.warning("html2markdown api failed; fallback to local converter")
        return self._converter.convert(html_content)

    async def _request_json(
        self,
        method: str,
        path: str,
        json_body: Optional[Dict[str, Any]] = None,
        retried: bool = False,
    ) -> Dict[str, Any]:
        token = await self._tokens.get_token(self._user_id)
        headers = self._headers(token)
        client = await self._client()
        url = f"{self._base}{path}"
        try:
            resp = await client.request(method, url, headers=headers, json=json_body, timeout=30.0)
        except httpx.HTTPError as exc:
            raise ICenterPageError(f"iCenter 请求失败: {exc}") from exc
        payload: Dict[str, Any]
        try:
            payload = resp.json()
        except ValueError:
            payload = {}
        if self._is_auth_failure(resp.status_code, payload):
            if retried:
                raise ICenterPageError("需要重新登录")
            try:
                await self._tokens.refresh(self._user_id)
            except TokenLoginError as exc:
                raise ICenterPageError("需要重新登录") from exc
            return await self._request_json(method, path, json_body=json_body, retried=True)
        if resp.status_code >= 400:
            raise ICenterPageError(f"iCenter HTTP {resp.status_code}")
        code = ((payload.get("code") or {}) if isinstance(payload.get("code"), dict) else {})
        code_val = str(code.get("code") or "0000")
        if payload and code_val not in {"0000", ""}:
            raise ICenterPageError(str(code.get("msg") or f"iCenter 业务失败 {code_val}"))
        return payload if isinstance(payload, dict) else {}

    def _headers(self, token: str) -> Dict[str, str]:
        return {
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/json;charset=UTF-8",
            "X-Auth-Value": token,
            "X-Emp-No": self._user_id,
            "X-Lang-Id": "zh_CN",
            "X-Tenant-Id": "ZTE",
        }

    def _is_auth_failure(self, status: int, payload: Dict[str, Any]) -> bool:
        if status in {401, 403}:
            return True
        code = payload.get("code") if isinstance(payload, dict) else None
        blob = ""
        if isinstance(code, dict):
            blob = f"{code.get('code', '')} {code.get('msg', '')} {code.get('msgId', '')}"
        elif code:
            blob = str(code)
        text = blob.lower()
        return any(marker in text for marker in _AUTH_MARKERS)

    async def _client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient()
        return self._http
