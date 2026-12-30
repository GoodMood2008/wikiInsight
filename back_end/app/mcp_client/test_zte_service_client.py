"""
test_zte_service_client.py — mcp 版本适配：streamable_http 导入 + httpx/httpx2 client 选择。
"""
from __future__ import annotations

import inspect
from types import SimpleNamespace

from back_end.app.mcp_client import zte_service_client as mod


class TestCallOk:
    def test_mcp1_isError_false_is_ok(self) -> None:
        assert mod._call_ok(SimpleNamespace(isError=False)) is True

    def test_mcp1_isError_true_is_fail(self) -> None:
        assert mod._call_ok(SimpleNamespace(isError=True)) is False

    def test_mcp2_is_error_false_is_ok(self) -> None:
        assert mod._call_ok(SimpleNamespace(is_error=False)) is True

    def test_mcp2_is_error_true_is_fail(self) -> None:
        assert mod._call_ok(SimpleNamespace(is_error=True)) is False

    def test_prefer_is_error_when_both_present(self) -> None:
        # mcp 2.x 优先 is_error；两者并存时以 is_error 为准
        assert mod._call_ok(SimpleNamespace(isError=False, is_error=True)) is False

    def test_missing_attrs_treated_as_ok(self) -> None:
        assert mod._call_ok(SimpleNamespace()) is True


class TestStreamableHttpClientImport:
    def test_module_imports_without_importerror(self) -> None:
        """mcp==2.1.1 必须能 import streamable_http_client。"""
        assert callable(mod.streamable_http_client)

    def test_streamable_signature_uses_http_client(self) -> None:
        """mcp 2.x streamable_http_client 参数为 http_client，不再接受 factory。"""
        params = inspect.signature(mod.streamable_http_client).parameters
        assert "http_client" in params
        assert "httpx_client_factory" not in params

    def test_source_does_not_call_legacy_name(self) -> None:
        src = inspect.getsource(mod.ZteServiceClient._execute_with_transport)
        assert "streamablehttp_client(" not in src
        assert "streamable_http_client(" in src

    def test_source_streamable_passes_http_client(self) -> None:
        src = inspect.getsource(mod.ZteServiceClient._execute_with_transport)
        assert "http_client=http_client" in src
        # SSE 仍用 httpx_client_factory
        assert "httpx_client_factory=_no_proxy_httpx_client" in src

    def test_source_uses_call_ok_not_bare_isError(self) -> None:
        src = inspect.getsource(mod.ZteServiceClient._execute_with_transport)
        assert "_call_ok(response)" in src
        assert "response.isError" not in src


class TestHttpClientFactoryByMcpMajor:
    def test_factory_uses_version_selected_client(self) -> None:
        """mcp≥2 → httpx2.AsyncClient；mcp<2 → httpx.AsyncClient（无 .sse 要求）。"""
        client = mod._no_proxy_httpx_client(timeout=1.0)
        try:
            assert client.__class__ is mod._HttpClient
            if mod._MCP_MAJOR >= 2:
                assert mod._HttpClient.__module__.startswith("httpx2")
                assert hasattr(client, "sse")
            else:
                assert mod._HttpClient.__module__ in {"httpx", "httpx._client"}
        finally:
            # AsyncClient 同步构造后仍可 aclose；测试里用 close 兼容
            close = getattr(client, "close", None)
            if callable(close):
                close()

    def test_mcp_major_is_positive_int(self) -> None:
        assert isinstance(mod._MCP_MAJOR, int)
        assert mod._MCP_MAJOR >= 1
