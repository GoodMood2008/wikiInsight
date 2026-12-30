"""
ZTE MCP 服务客户端 — 通过 SSE/streamable-http 调用 ZTE 统一认证服务。
链路位置：AuthService.login() → ZteServiceClient.login() → MCP 服务
裁剪范围：仅 login 方法，不含 ICenter/Git/PID 等操作。
"""
from __future__ import annotations

import logging
import os
from importlib.metadata import version as _pkg_version
from typing import Literal, Tuple

from mcp.client.session import ClientSession
from mcp.client.sse import sse_client
from mcp.client.streamable_http import streamable_http_client

from back_end.app.mcp_client.zte_service_type import LoginPara, MethodName

logger = logging.getLogger(__name__)

try:
    _MCP_MAJOR = int(_pkg_version("mcp").split(".")[0])
except Exception:  # pragma: no cover
    _MCP_MAJOR = 1

# mcp 2.x sse_client 要求 AsyncClient 具备 .sse()（仅 httpx2）。
if _MCP_MAJOR >= 2:
    from httpx2 import AsyncClient as _HttpClient
else:  # pragma: no cover - requirements 已锁 mcp==2.1.1
    from httpx import AsyncClient as _HttpClient


def _call_ok(response) -> bool:
    """判断 call_tool 结果是否成功。

    mcp 2.x 字段为 is_error；部分回包/旧客户端仍可能带 isError。
    协议级错误已由 call_tool 抛异常，故两者都取不到时视为成功。
    """
    for attr in ("is_error", "isError"):
        if hasattr(response, attr):
            return not getattr(response, attr)
    return True


def _no_proxy_httpx_client(**kwargs):
    """创建不走系统代理的 httpx 客户端，避免 socks:// 代理协议不兼容。"""
    saved = {}
    for key in (
        "all_proxy",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "HTTP_PROXY",
        "HTTPS_PROXY",
    ):
        if key in os.environ:
            saved[key] = os.environ.pop(key)
    try:
        return _HttpClient(**kwargs)
    finally:
        os.environ.update(saved)


class ZteServiceClient:
    def __init__(
        self,
        remote_ip: str,
        port: int = 9500,
        transport: Literal["sse", "streamable-http"] = "sse",
    ):
        """
        ZTE Service Client

        Args:
            remote_ip: MCP 服务 IP 地址
            port: 服务端口，默认 9500
            transport: 传输方式，支持 "sse" 或 "streamable-http"
        """
        self.transport = transport

        # 如果配置了容器名，使用容器内网络
        zte_service_name = os.environ.get("ZTE_SERVICE_MCPSERVER", None)
        if zte_service_name:
            base_url = f"http://{zte_service_name}:9205"
        else:
            base_url = f"http://{remote_ip}:{port}"

        if transport == "sse":
            self.server_url = f"{base_url}/sse"
        elif transport == "streamable-http":
            self.server_url = f"{base_url}/mcp"
        else:
            raise ValueError(f"Unsupported transport: {transport}")

        logger.info(
            f"ZteServiceClient initialized: {self.server_url}, transport: {self.transport}"
        )

    async def _execute_with_transport(self, method_name: str, arguments: dict):
        """使用指定的传输方式执行 MCP 请求"""
        if self.transport == "sse":
            async with sse_client(
                self.server_url, httpx_client_factory=_no_proxy_httpx_client
            ) as streams:
                async with ClientSession(*streams) as session:
                    await session.initialize()
                    response = await session.call_tool(
                        name=method_name, arguments=arguments
                    )
                    result = ""
                    if response.content:
                        result = response.content[0].text
                    return _call_ok(response), result
        elif self.transport == "streamable-http":
            # mcp 2.x：参数为 http_client=（不再接受 httpx_client_factory）
            http_client = _no_proxy_httpx_client()
            try:
                async with streamable_http_client(
                    self.server_url, http_client=http_client
                ) as streams:
                    async with ClientSession(streams[0], streams[1]) as session:
                        await session.initialize()
                        response = await session.call_tool(
                            name=method_name, arguments=arguments
                        )
                        result = ""
                        if response.content:
                            result = response.content[0].text
                        return _call_ok(response), result
            finally:
                await http_client.aclose()
        else:
            raise ValueError(f"Unsupported transport: {self.transport}")

    async def login(self, login_para: LoginPara) -> Tuple[bool, str]:
        """调 MCP 服务的 login 工具验证 ZTE 凭证"""
        logger.info(f"ZteServiceClient login: {self.server_url}")
        arguments = login_para.model_dump()
        return await self._execute_with_transport(MethodName.login.value, arguments)
