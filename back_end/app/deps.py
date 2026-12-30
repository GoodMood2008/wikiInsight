"""
依赖项：Database 单例注入，供 router 使用。
"""
from __future__ import annotations

from back_end.database.admin_database import AdminDatabase
from back_end.database.llm_config_database import LLMConfigDatabase
from back_end.config.admin_config import AdminConfig


def get_admin_database() -> AdminDatabase:
    return AdminDatabase()


def get_llm_config_database() -> LLMConfigDatabase:
    return LLMConfigDatabase()


def get_admin_config() -> type[AdminConfig]:
    return AdminConfig
