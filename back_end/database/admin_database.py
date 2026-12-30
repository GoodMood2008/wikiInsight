from __future__ import annotations

"""
AdminDatabase：管理员用户表（admin_users）的 SQLite 访问。

职责：
- 维护管理员 user_id 列表
- 为 AdminConfig / 依赖注入提供最小 CRUD
"""

import os
import sqlite3
from typing import List

from back_end.config.settings import WIKI_INSIGHT_PERSISTENCE_DIR


def _db_path() -> str:
    return os.path.join(WIKI_INSIGHT_PERSISTENCE_DIR, "admin.db")


class AdminDatabase:
    _instance: "AdminDatabase | None" = None

    def __new__(cls) -> "AdminDatabase":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        os.makedirs(os.path.dirname(_db_path()), exist_ok=True)
        self._ensure_tables()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(_db_path())
        self._ensure_tables()
        return conn

    def _ensure_tables(self) -> None:
        conn = sqlite3.connect(_db_path())
        conn.execute(
                """
                CREATE TABLE IF NOT EXISTS admin_users (
                    user_id TEXT PRIMARY KEY,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
        )
        conn.commit()

    # ---------- CRUD ----------
    def list_admins(self) -> List[str]:
        with self._connect() as conn:
            cur = conn.execute("SELECT user_id FROM admin_users ORDER BY user_id")
            rows = cur.fetchall()
        return [r[0] for r in rows]

    def add_admin(self, user_id: str) -> None:
        user_id = str(user_id).strip()
        if not user_id:
            raise ValueError("user_id 不能为空")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO admin_users (user_id)
                VALUES (?)
                """,
                (user_id,),
            )
            conn.commit()

    def remove_admin(self, user_id: str) -> None:
        user_id = str(user_id).strip()
        if not user_id:
            raise ValueError("user_id 不能为空")
        with self._connect() as conn:
            conn.execute("DELETE FROM admin_users WHERE user_id = ?", (user_id,))
            conn.commit()

    def is_admin(self, user_id: str) -> bool:
        user_id = str(user_id).strip()
        if not user_id:
            return False
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT 1 FROM admin_users WHERE user_id = ? LIMIT 1", (user_id,)
            )
            row = cur.fetchone()
        return row is not None

