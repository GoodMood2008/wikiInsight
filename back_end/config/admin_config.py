from __future__ import annotations

"""
管理员配置：基于 SQLite admin_users 表的轻量封装。

默认管理员为当前你的工号：10041713。
"""

from typing import List

from back_end.database.admin_database import AdminDatabase

DEFAULT_ADMIN_ID = "10041713"


class AdminConfig:
    """管理员配置（基于 AdminDatabase）"""

    @classmethod
    def _db(cls) -> AdminDatabase:
        return AdminDatabase()

    @classmethod
    def ensure_default_admin(cls) -> None:
        """确保默认管理员存在。"""
        db = cls._db()
        if not db.is_admin(DEFAULT_ADMIN_ID):
            db.add_admin(DEFAULT_ADMIN_ID)

    @classmethod
    def is_admin(cls, user_id: str | None) -> bool:
        """登录后唯一管理员是默认工号 10041713。"""
        return str(user_id or "").strip() == DEFAULT_ADMIN_ID

    @classmethod
    def list_admin_ids(cls) -> List[str]:
        """获取所有管理员 ID。"""
        cls.ensure_default_admin()
        return cls._db().list_admins()

    @classmethod
    def add_admin(cls, user_id: str) -> None:
        """添加管理员。"""
        cls._db().add_admin(user_id)

    @classmethod
    def remove_admin(cls, user_id: str) -> None:
        """移除管理员（保护默认管理员）。"""
        if user_id == DEFAULT_ADMIN_ID:
            return
        cls._db().remove_admin(user_id)

