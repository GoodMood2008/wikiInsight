"""
test_icenter_page_client.py — token 过期后内部重登并重试，结果不含 token。
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock

import httpx
import pytest

from back_end.wikiinsight.icenter_page_client import ICenterPageClient, ICenterPageError


def _json_response(status: int, payload: dict) -> httpx.Response:
    return httpx.Response(status, json=payload)


class TestICenterPageClient:
    @pytest.mark.asyncio
    async def test_expired_token_retries_once(self) -> None:
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            token = request.headers.get("X-Auth-Value")
            if token == "old":
                return _json_response(401, {"code": {"code": "0002", "msg": "token expired"}})
            if request.url.path.endswith("/html2markdown"):
                return _json_response(200, {"code": {"code": "0000"}, "bo": "正文"})
            return _json_response(
                200,
                {
                    "code": {"code": "0000"},
                    "bo": {
                        "title": "页A",
                        "updateDate": "2026-12-01 12:00:00",
                        "contentBody": "<p>正文</p>",
                    },
                },
            )

        tokens = AsyncMock()
        tokens.get_token = AsyncMock(side_effect=["old", "new", "new"])
        tokens.refresh = AsyncMock(return_value="new")
        transport = httpx.MockTransport(handler)
        http = httpx.AsyncClient(transport=transport)
        client = ICenterPageClient("u1", token_service=tokens, http=http)
        page = await client.get_page("space1", "page1")
        assert page["title"] == "页A"
        assert "token" not in json.dumps(page).lower()
        tokens.refresh.assert_awaited()
        await http.aclose()

    @pytest.mark.asyncio
    async def test_relogin_failure(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return _json_response(401, {"code": {"code": "0002", "msg": "expired"}})

        tokens = AsyncMock()
        tokens.get_token = AsyncMock(return_value="old")
        from back_end.wikiinsight.icenter_token_service import TokenLoginError

        tokens.refresh = AsyncMock(side_effect=TokenLoginError("需要重新登录"))
        http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        client = ICenterPageClient("u1", token_service=tokens, http=http)
        with pytest.raises(ICenterPageError):
            await client.get_page("space1", "page1")
        await http.aclose()
