"""
back_end 配置：数据库路径与默认参数。

使用相对路径（依赖启动时 cwd），统一落在 `.wiki_insight/` 中。
"""
from __future__ import annotations

import os

DATA_ROOT = ".wiki_insight"
WIKI_INSIGHT_PERSISTENCE_DIR = os.path.join(DATA_ROOT, "persistence", "back_end")

# LLM 配置库
_DEFAULT_LLM_DB_PATH = os.path.join(
    DATA_ROOT, "persistence", "llm_config", "llm_config.db"
)


def get_llm_db_path() -> str:
    """返回当前进程应使用的 LLM 配置库路径（每次调用都读环境变量）。"""
    return os.environ.get("WIKI_INSIGHT_LLM_DB_PATH", _DEFAULT_LLM_DB_PATH)


WIKI_INSIGHT_LLM_DB_PATH = get_llm_db_path()


def ensure_wiki_insight_persistence_dir() -> None:
    """确保持久化目录存在（各 Database 初始化时也会创建）。"""
    os.makedirs(WIKI_INSIGHT_PERSISTENCE_DIR, exist_ok=True)
    os.makedirs(os.path.dirname(_DEFAULT_LLM_DB_PATH), exist_ok=True)
