"""
登录凭证本地存储 — 登录时加密缓存密码。
链路：routers/auth.py login→save。
强约束：禁止写入 .wiki_insight/（与业务态 volume 解耦）；默认 /tmp/wiki_insight_cred_private。
"""
from __future__ import annotations

import json
import logging
import os
import re
from pathlib import Path

from back_end.tools.crypto_utils import decrypt, encrypt

logger = logging.getLogger(__name__)

DEFAULT_CRED_ROOT = Path("/tmp/wiki_insight_cred_private")
_ENV_CRED_ROOT = "WIKI_INSIGHT_CRED_ROOT"
_SAFE_USERID = re.compile(r"[^A-Za-z0-9._-]+")


class CredentialStore:
    """按 userid 加密读写本地密码文件（AES via crypto_utils）。"""

    def __init__(self, root: Path | None = None) -> None:
        if root is not None:
            self._root = Path(root)
        else:
            env = (os.environ.get(_ENV_CRED_ROOT) or "").strip()
            self._root = Path(env) if env else DEFAULT_CRED_ROOT
        root_str = str(self._root.resolve()) if self._root.exists() else str(self._root)
        # 防御路径解析后也可能含 .wiki_insight；未创建时用原始字符串检查
        check = str(self._root)
        if ".wiki_insight" in check.replace("\\", "/"):
            raise ValueError(
                "CredentialStore root must not be under .wiki_insight "
                f"(got {self._root!s}); use /tmp or WIKI_INSIGHT_CRED_ROOT"
            )
        # resolve 后再检一次（env 指向含 .wiki_insight 的已存在路径）
        try:
            resolved = str(self._root.resolve())
        except OSError:
            resolved = root_str
        if ".wiki_insight" in resolved.replace("\\", "/"):
            raise ValueError(
                "CredentialStore root must not be under .wiki_insight "
                f"(got {resolved})"
            )

    @property
    def root(self) -> Path:
        return self._root

    @staticmethod
    def sanitize_userid(userid: str) -> str:
        """仅保留 [A-Za-z0-9._-]；空则拒绝。"""
        cleaned = _SAFE_USERID.sub("", (userid or "").strip())
        if not cleaned:
            raise ValueError("userid is empty after sanitize")
        return cleaned

    def _path_for(self, userid: str) -> Path:
        safe = self.sanitize_userid(userid)
        return self._root / f"{safe}_private.json"

    def save(self, userid: str, password: str) -> None:
        safe = self.sanitize_userid(userid)
        self._root.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(self._root, 0o700)
        except OSError:
            pass
        path = self._path_for(safe)
        payload = {
            "work_id": safe,
            "private": encrypt(password),
        }
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:
            logger.warning("chmod 0600 failed for %s", path)

    def load_password(self, userid: str) -> str | None:
        try:
            path = self._path_for(userid)
        except ValueError:
            return None
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            cipher = data.get("private")
            if not isinstance(cipher, str) or not cipher:
                return None
            return decrypt(cipher)
        except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.warning("load_password failed for %s: %s", userid, exc)
            return None

    def delete(self, userid: str) -> None:
        try:
            path = self._path_for(userid)
        except ValueError:
            return
        try:
            path.unlink(missing_ok=True)
        except OSError as exc:
            logger.warning("delete credential failed for %s: %s", userid, exc)
