"""
认证包 — 本地 JWT 签发/验证 + MCP 凭证校验。
链路位置：routers/auth.py → AuthService → JWTManager / ZteServiceClient
裁剪范围：仅认证，不含用户存储或权限管理。
"""
