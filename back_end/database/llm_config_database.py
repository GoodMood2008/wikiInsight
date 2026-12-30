import os
import sqlite3
import threading
from typing import Dict, List, Optional

from back_end.config.settings import get_llm_db_path


class LLMConfigDatabase:
    """LLM 配置数据库（sqlite3），单例实现。

    存储：
    - user_api_keys：user_id -> mass_key + default_model
    - llm_model_configs：用户自定义模型配置（public/private）
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        path = get_llm_db_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # 初始化时确保表存在
        with self._connect_raw() as conn:
            self._ensure_tables(conn)

    # ---------- internal helpers ----------
    def _connect_raw(self) -> sqlite3.Connection:
        conn = sqlite3.connect(get_llm_db_path())
        conn.row_factory = sqlite3.Row
        return conn

    def _connect(self) -> sqlite3.Connection:
        # 测试环境里可能会删除 db 文件；为保证表始终存在，每次连接都兜底创建表。
        conn = self._connect_raw()
        self._ensure_tables(conn)
        return conn

    def _ensure_tables(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_api_keys (
                user_id TEXT PRIMARY KEY,
                mass_key TEXT NOT NULL,
                default_model TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS llm_model_configs (
                name TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                model_name TEXT NOT NULL,
                open_api_key TEXT NOT NULL,
                base_url TEXT NOT NULL,
                scope TEXT NOT NULL CHECK (scope IN ('public','private')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, model_name, base_url)
            )
            """
        )
        # migration: add context_window and max_output_tokens columns
        existing_cols = {
            row[1] for row in conn.execute("PRAGMA table_info(llm_model_configs)").fetchall()
        }
        if "context_window" not in existing_cols:
            conn.execute(
                "ALTER TABLE llm_model_configs ADD COLUMN context_window INTEGER NOT NULL DEFAULT 128000"
            )
        if "max_output_tokens" not in existing_cols:
            conn.execute(
                "ALTER TABLE llm_model_configs ADD COLUMN max_output_tokens INTEGER NOT NULL DEFAULT 8000"
            )
        if "use_proxy" not in existing_cols:
            conn.execute(
                "ALTER TABLE llm_model_configs ADD COLUMN use_proxy INTEGER NOT NULL DEFAULT 0"
            )
        if "thinking_enabled" not in existing_cols:
            conn.execute(
                "ALTER TABLE llm_model_configs "
                "ADD COLUMN thinking_enabled INTEGER NOT NULL DEFAULT 1"
            )
        conn.commit()

    @staticmethod
    def _validate_non_empty(**kwargs) -> None:
        for key, value in kwargs.items():
            if value is None or (isinstance(value, str) and value.strip() == ""):
                raise ValueError(f"{key} 不能为空")

    @staticmethod
    def _validate_scope(scope: str) -> None:
        if scope not in ("public", "private"):
            raise ValueError("scope 必须为 public 或 private")

    # ---------- user_api_keys ----------
    def update_user_default_model(
        self, user_id: str, default_model: Optional[str] = None
    ) -> None:
        self._validate_non_empty(user_id=user_id)
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT user_id FROM user_api_keys WHERE user_id=?",
                (user_id,),
            )
            if cur.fetchone() is None:
                conn.execute(
                    """
                    INSERT INTO user_api_keys (user_id, mass_key, default_model)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, user_id, default_model),
                )
            else:
                conn.execute(
                    """
                    UPDATE user_api_keys
                    SET default_model=?, updated_at=CURRENT_TIMESTAMP
                    WHERE user_id=?
                    """,
                    (default_model, user_id),
                )
            conn.commit()

    def get_user_mass_key(self, user_id: str) -> Optional[Dict]:
        self._validate_non_empty(user_id=user_id)
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT user_id, mass_key, default_model, created_at, updated_at FROM user_api_keys WHERE user_id=?",
                (user_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def get_user_default_model(self, user_id: str) -> Optional[str]:
        self._validate_non_empty(user_id=user_id)
        with self._connect() as conn:
            cur = conn.execute(
                "SELECT default_model FROM user_api_keys WHERE user_id=?",
                (user_id,),
            )
            row = cur.fetchone()
            return row["default_model"] if row else None

    # ---------- llm_model_configs ----------
    def create_model_config(
        self,
        name: str,
        user_id: str,
        model_name: str,
        open_api_key: str,
        base_url: str,
        scope: str,
        context_window: int = 128000,
        max_output_tokens: int = 8000,
        use_proxy: bool = False,
        thinking_enabled: bool = True,
    ) -> None:
        self._validate_non_empty(
            name=name,
            user_id=user_id,
            model_name=model_name,
            open_api_key=open_api_key,
            base_url=base_url,
            scope=scope,
        )
        self._validate_scope(scope)
        try:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO llm_model_configs
                    (name, user_id, model_name, open_api_key, base_url, scope,
                     context_window, max_output_tokens, use_proxy, thinking_enabled)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (name, user_id, model_name, open_api_key, base_url, scope,
                     context_window, max_output_tokens, int(use_proxy),
                     int(thinking_enabled)),
                )
                conn.commit()
        except sqlite3.IntegrityError as exc:
            msg = str(exc).lower()
            if "unique" in msg or "primary key" in msg:
                raise ValueError(f"模型配置别名已存在: {name}") from exc
            raise ValueError(f"插入失败: {exc}") from exc

    def get_model_config(self, name: str) -> Optional[Dict]:
        self._validate_non_empty(name=name)
        with self._connect() as conn:
            cur = conn.execute(
                """
                SELECT name, user_id, model_name, open_api_key, base_url, scope,
                       context_window, max_output_tokens, use_proxy, thinking_enabled,
                       created_at, updated_at
                FROM llm_model_configs
                WHERE name=?
                """,
                (name,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def delete_model_config(self, user_id: str, name: str) -> None:
        self._validate_non_empty(user_id=user_id, name=name)
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM llm_model_configs WHERE user_id=? AND name=?",
                (user_id, name),
            )
            conn.commit()
            if cur.rowcount == 0:
                raise ValueError("记录不存在或无权限删除")

    def update_model_config(
        self,
        user_id: str,
        name: str,
        model_name: str,
        open_api_key: str,
        base_url: str,
        scope: str,
        context_window: int = 128000,
        max_output_tokens: int = 8000,
        use_proxy: bool = False,
        thinking_enabled: Optional[bool] = None,
    ) -> None:
        self._validate_non_empty(
            user_id=user_id,
            name=name,
            model_name=model_name,
            open_api_key=open_api_key,
            base_url=base_url,
            scope=scope,
        )
        self._validate_scope(scope)
        try:
            with self._connect() as conn:
                if thinking_enabled is None:
                    existing = conn.execute(
                        "SELECT thinking_enabled FROM llm_model_configs "
                        "WHERE user_id=? AND name=?",
                        (user_id, name),
                    ).fetchone()
                    te = int(existing["thinking_enabled"]) if existing else 1
                else:
                    te = int(thinking_enabled)
                cur = conn.execute(
                    """
                    UPDATE llm_model_configs
                    SET model_name=?, open_api_key=?, base_url=?, scope=?,
                        context_window=?, max_output_tokens=?, use_proxy=?,
                        thinking_enabled=?, updated_at=CURRENT_TIMESTAMP
                    WHERE user_id=? AND name=?
                    """,
                    (model_name, open_api_key, base_url, scope,
                     context_window, max_output_tokens, int(use_proxy), te,
                     user_id, name),
                )
                conn.commit()
                if cur.rowcount == 0:
                    raise ValueError("记录不存在或无权限更新")
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"更新失败: {exc}") from exc

    def list_model_configs_visible_to_user(self, user_id: str) -> List[Dict]:
        """返回用户可见模型：public + 自己的 private。"""
        self._validate_non_empty(user_id=user_id)
        with self._connect() as conn:
            cur = conn.execute(
                """
                SELECT name, user_id, model_name, open_api_key, base_url, scope,
                       context_window, max_output_tokens, use_proxy, thinking_enabled,
                       created_at, updated_at
                FROM llm_model_configs
                WHERE scope='public' OR user_id=?
                ORDER BY datetime(created_at) ASC
                """,
                (user_id,),
            )
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    def list_same_model_keys(self, user_id: str, model_name_alpha: str) -> List[Dict]:
        """系统级权限：根据用户默认模型的 model_name + base_url，查全库所有匹配 key。

        流程：model_name_alpha → 该配置的 model_name + base_url → 全库同 model_name + base_url 的所有记录。
        不限制 scope，不限制 user_id，用于运行时多 Key 池化。
        """
        self._validate_non_empty(user_id=user_id, model_name_alpha=model_name_alpha)
        with self._connect() as conn:
            cur = conn.execute(
                """
                SELECT c.name, c.user_id, c.model_name, c.open_api_key, c.base_url,
                       c.scope, c.context_window, c.max_output_tokens, c.use_proxy,
                       c.thinking_enabled
                FROM llm_model_configs c
                JOIN llm_model_configs m
                  ON m.name = ? AND m.user_id = ?
                WHERE c.model_name = m.model_name
                  AND c.base_url   = m.base_url
                ORDER BY c.user_id, c.name
                """,
                (model_name_alpha, user_id),
            )
            rows = cur.fetchall()
            return [dict(r) for r in rows]

