"""
JWT 管理器 — HS256 签发/验证，纯 Python 实现，零第三方依赖。
链路位置：AuthService.create_tokens() / verify_token() → JWTManager
裁剪范围：完整拷贝，仅清理 import 路径。
"""
import os
import json
import time
import hmac
import hashlib
import base64
import logging

from fastapi import HTTPException

logger = logging.getLogger(__name__)


class JWTManager:
    """
    极简 JWT 管理器（HS256），用于签发/验证 access_token 与 refresh_token。

    - 仅支持 HS256，对称密钥签名
    - 通过 exp 字段做过期校验
    - 不依赖任何第三方 JWT 库，方便在工具层复用
    """

    def __init__(self) -> None:
        secret_key = os.getenv("JWT_SECRET_KEY", "WikiInsight-DEFAULT-JWT-SECRET-CHANGE-ME")
        algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        expire_days_str = os.getenv("JWT_EXPIRE_DAYS", "30")
        try:
            expire_days = int(expire_days_str)
        except ValueError:
            expire_days = 30
        if algorithm != "HS256":
            raise ValueError("Only HS256 is supported in this minimal implementation")
        if not secret_key:
            raise ValueError("JWT_SECRET_KEY is required")
        self.secret_key = secret_key.encode("utf-8")
        self.algorithm = algorithm
        self.expire_seconds = expire_days * 24 * 3600

    def _b64url_encode(self, data: bytes) -> str:
        try:
            return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")
        except Exception as e:
            logger.error("JWTManager._b64url_encode failed: %s", e, exc_info=True)
            raise HTTPException(status_code=500, detail="Failed to encode token")

    def _b64url_decode(self, data: str) -> bytes:
        try:
            padding = "=" * (-len(data) % 4)
            return base64.urlsafe_b64decode((data + padding).encode("utf-8"))
        except Exception as e:
            logger.error(
                "JWTManager._b64url_decode failed for data prefix '%s...': %s",
                data[:20], e, exc_info=True,
            )
            raise HTTPException(status_code=401, detail="Invalid token encoding")

    def _sign(self, msg: bytes) -> str:
        sig = hmac.new(self.secret_key, msg, hashlib.sha256).digest()
        return self._b64url_encode(sig)

    def _encode(self, payload: dict) -> str:
        header = {"alg": self.algorithm, "typ": "JWT"}
        header_b64 = self._b64url_encode(
            json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        )
        payload_b64 = self._b64url_encode(
            json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        )
        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        signature_b64 = self._sign(signing_input)
        return f"{header_b64}.{payload_b64}.{signature_b64}"

    def _decode_and_verify(self, token: str) -> dict:
        try:
            header_b64, payload_b64, signature_b64 = token.split(".")
        except ValueError:
            logger.warning("JWTManager._decode_and_verify: invalid token format: '%s'", token)
            raise HTTPException(status_code=401, detail="Invalid token format")

        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = self._sign(signing_input)
        if not hmac.compare_digest(expected_sig, signature_b64):
            logger.warning(
                "JWTManager._decode_and_verify: signature mismatch for token starting with '%s...'",
                token[:20],
            )
            raise HTTPException(status_code=401, detail="Invalid token signature")

        try:
            payload_bytes = self._b64url_decode(payload_b64)
            payload = json.loads(payload_bytes.decode("utf-8"))
        except HTTPException:
            raise
        except Exception as e:
            logger.error(
                "JWTManager._decode_and_verify: invalid payload for token '%s...': %s",
                token[:20], e, exc_info=True,
            )
            raise HTTPException(status_code=401, detail="Invalid token payload")

        exp = payload.get("exp")
        if not isinstance(exp, (int, float)) or time.time() > float(exp):
            logger.info(
                "JWTManager._decode_and_verify: token expired at %s (now=%s)",
                exp, time.time(),
            )
            raise HTTPException(status_code=401, detail="Token expired")

        return payload

    def create_token(self, userid: str, token_type: str) -> str:
        now = int(time.time())
        payload = {
            "sub": userid,
            "token_type": token_type,
            "iat": now,
            "exp": now + self.expire_seconds,
        }
        return self._encode(payload)

    def verify_token(self, token: str, expected_type: str = "access") -> str:
        payload = self._decode_and_verify(token)
        token_type = payload.get("token_type")
        if token_type != expected_type:
            raise HTTPException(status_code=401, detail="Invalid token type")
        userid = payload.get("sub")
        if not userid:
            raise HTTPException(status_code=401, detail="Invalid token subject")
        return str(userid)
