"""
认证服务 — 本地 JWT 签发/验证 + MCP 凭证校验。
链路位置：routers/auth.py → AuthService → JWTManager / ZteServiceClient
裁剪范围：仅认证（login/verify），不含用户存储、权限管理。
"""
import logging
from typing import Optional, Tuple

from back_end.app.auth.jwt_manager import JWTManager
from back_end.app.mcp_client.mcp_server_config import MCPConfig
from back_end.app.mcp_client.zte_service_client import ZteServiceClient
from back_end.app.mcp_client.zte_service_type import LoginPara

logger = logging.getLogger(__name__)


class AuthService:
    """本地认证服务：校验账号并签发 JWT。"""

    _mcp_config: Optional[MCPConfig] = None

    @classmethod
    def _get_mcp_config(cls) -> MCPConfig:
        """延迟加载 MCP 配置，避免 import 阶段读文件导致启动失败。"""
        if cls._mcp_config is None:
            cls._mcp_config = MCPConfig.from_yaml()
        return cls._mcp_config

    @classmethod
    def reload_mcp_config(cls) -> None:
        """强制重新加载 MCP 配置（配置文件变更后调用）。"""
        cls._mcp_config = None

    async def login(self, userid: str, password: str) -> Tuple[bool, str]:
        """
        调 MCP 服务验证 ZTE 凭证。
        MCP 连接仅在 login 时建立，check/me/logout 均为纯本地操作。
        """
        cfg = self._get_mcp_config()
        client = ZteServiceClient(cfg.zte_service_mcp_server_ip)
        return await client.login(LoginPara(user_id=userid, password=password))

    def create_tokens(self, userid: str) -> Tuple[str, str]:
        """签发 JWT access_token + refresh_token。"""
        jwt = JWTManager()
        return jwt.create_token(userid, "access"), jwt.create_token(userid, "refresh")

    def verify_token(self, token: str) -> str:
        """验证 JWT，返回 userid。验证失败抛出 HTTPException(401)。"""
        return JWTManager().verify_token(token)

    def get_cookie_max_age(self) -> int:
        """获取 Cookie 有效期（秒），与 JWT 内部 exp 保持一致。"""
        return JWTManager().expire_seconds
