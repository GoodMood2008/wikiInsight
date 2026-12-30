"""
CredentialDatabase — 登录成功后按 userid 保存加密密码。
链路位置：auth login → 本类 → .wiki_insight/persistence/credentials。
当前范围：写入、读取明文（仅内部）、存在性查询。查询接口不返回密码。
"""
from __future__ import annotations

import os
import sqlite3
import threading
from typing import Optional

from back_end.config.settings import get_credential_db_path
from back_end.tools.crypto_utils import decrypt, encrypt


class CredentialDatabase:
    """SQLite 凭据库。密码加密存储，对外只提供内部读取。"""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = db_path or get_credential_db_path()
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(self._db_path) or ".", exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS credentials (
                    userid TEXT PRIMARY KEY,
                    password_enc TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def save(self, userid: str, password: str) -> None:
        uid = (userid or "").strip()
        if not uid:
            raise ValueError("userid is empty")
        if password is None:
            raise ValueError("password is empty")
        cipher = encrypt(password)
        with self._lock:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO credentials(userid, password_enc)
                    VALUES(?, ?)
                    ON CONFLICT(userid) DO UPDATE SET password_enc=excluded.password_enc
                    """,
                    (uid, cipher),
                )
                conn.commit()

    def load_password(self, userid: str) -> Optional[str]:
        uid = (userid or "").strip()
        if not uid:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT password_enc FROM credentials WHERE userid=?",
                (uid,),
            ).fetchone()
        if row is None:
            return None
        try:
            return decrypt(row["password_enc"])
        except Exception:
            return None

    def has_credentials(self, userid: str) -> bool:
        return self.load_password(userid) is not None


_INSTANCE: Optional[CredentialDatabase] = None
_INSTANCE_LOCK = threading.Lock()


def get_credential_database() -> CredentialDatabase:
    """进程内默认凭据库。测试可改环境变量后 reset。"""
    global _INSTANCE
    with _INSTANCE_LOCK:
        path = get_credential_db_path()
        if _INSTANCE is None or _INSTANCE._db_path != path:
            _INSTANCE = CredentialDatabase(path)
        return _INSTANCE


def reset_credential_database() -> None:
    global _INSTANCE
    with _INSTANCE_LOCK:
        _INSTANCE = None
