import os
import tempfile
import unittest
from unittest import mock


class TestLLMConfigDatabase(unittest.TestCase):
    """
    通过环境变量 WIKI_INSIGHT_LLM_DB_PATH 指向临时库，与正式 llm_config.db 隔离。
    """

    def setUp(self) -> None:
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self._llm_test_db = path
        self._env = mock.patch.dict(os.environ, {"WIKI_INSIGHT_LLM_DB_PATH": path})
        self._env.start()
        self.addCleanup(self._tear_down)

        from back_end.database.llm_config_database import LLMConfigDatabase

        LLMConfigDatabase._instance = None  # type: ignore[attr-defined]

    def _tear_down(self) -> None:
        from back_end.database.llm_config_database import LLMConfigDatabase

        try:
            self._env.stop()
        finally:
            LLMConfigDatabase._instance = None  # type: ignore[attr-defined]
            p = getattr(self, "_llm_test_db", None)
            if p and os.path.exists(p):
                os.remove(p)

    def test_create_and_list_visible_models(self):
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config(
            name="m1",
            user_id="u1",
            model_name="gpt-4",
            open_api_key="sk-1",
            base_url="https://api.example.com",
            scope="private",
        )
        db.create_model_config(
            name="pub",
            user_id="u2",
            model_name="gpt-3.5",
            open_api_key="sk-2",
            base_url="https://api.example.com",
            scope="public",
        )

        visible_u1 = db.list_model_configs_visible_to_user("u1")
        names = [x["name"] for x in visible_u1]
        self.assertIn("m1", names)
        self.assertIn("pub", names)

        visible_u2 = db.list_model_configs_visible_to_user("u2")
        names2 = [x["name"] for x in visible_u2]
        self.assertIn("pub", names2)
        self.assertNotIn("m1", names2)

    def test_default_model_upsert(self):
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        self.assertIsNone(db.get_user_default_model("u1"))

        db.update_user_default_model("u1", "m1")
        self.assertEqual(db.get_user_default_model("u1"), "m1")

        db.update_user_default_model("u1", "m2")
        self.assertEqual(db.get_user_default_model("u1"), "m2")

    def test_list_same_model_keys_basic(self):
        """同 model_name + base_url 的多用户 key 应全部返回。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config("nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private")
        db.create_model_config("nc-v8-u2", "u2", "nebulacoder-v8.0", "KEY-B", "https://api/v1", "public")

        rows = db.list_same_model_keys("u1", "nc-v8")
        keys = [r["open_api_key"] for r in rows]
        self.assertEqual(len(keys), 2)
        self.assertIn("KEY-A", keys)
        self.assertIn("KEY-B", keys)

    def test_list_same_model_keys_excludes_different_model(self):
        """不同 model_name 的配置不应返回。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config("nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private")
        db.create_model_config("glm", "u2", "GLM-5.1", "KEY-C", "https://api/v1", "public")

        rows = db.list_same_model_keys("u1", "nc-v8")
        keys = [r["open_api_key"] for r in rows]
        self.assertEqual(keys, ["KEY-A"])

    def test_list_same_model_keys_excludes_different_url(self):
        """同 model_name 但不同 base_url 的配置不应返回。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config("nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private")
        db.create_model_config("nc-v8-other", "u2", "nebulacoder-v8.0", "KEY-B", "https://other-api/v1", "public")

        rows = db.list_same_model_keys("u1", "nc-v8")
        keys = [r["open_api_key"] for r in rows]
        self.assertEqual(keys, ["KEY-A"])

    def test_list_same_model_keys_duplicate_key_across_users(self):
        """不同用户配了相同 key 时，应返回多条（去重由上层处理）。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config("nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private")
        db.create_model_config("nc-prod", "u2", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "public")

        rows = db.list_same_model_keys("u1", "nc-v8")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["open_api_key"], "KEY-A")
        self.assertEqual(rows[1]["open_api_key"], "KEY-A")
        self.assertEqual(rows[0]["user_id"], "u1")
        self.assertEqual(rows[1]["user_id"], "u2")

    def test_list_same_model_keys_alias_not_found(self):
        """别名不存在时应返回空列表。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        rows = db.list_same_model_keys("u1", "not-exist")
        self.assertEqual(rows, [])

    def test_list_same_model_keys_returns_full_fields(self):
        """返回的每条记录应包含池化所需的全部字段。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config(
            "nc-v8", "u1", "nebulacoder-v8.0", "KEY-A", "https://api/v1", "private",
            context_window=256000, max_output_tokens=32000, use_proxy=True,
            thinking_enabled=False,
        )

        rows = db.list_same_model_keys("u1", "nc-v8")
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["model_name"], "nebulacoder-v8.0")
        self.assertEqual(r["base_url"], "https://api/v1")
        self.assertEqual(r["context_window"], 256000)
        self.assertEqual(r["max_output_tokens"], 32000)
        self.assertEqual(r["use_proxy"], 1)
        self.assertEqual(r["thinking_enabled"], 0)

    def test_thinking_enabled_default_and_update_keep(self):
        """create 默认 thinking_enabled=1；update None 不覆盖。"""
        from back_end.database.llm_config_database import LLMConfigDatabase

        db = LLMConfigDatabase()
        db.create_model_config(
            "m1", "u1", "gpt", "sk", "https://api/v1", "private",
        )
        row = db.get_model_config("m1")
        self.assertEqual(row["thinking_enabled"], 1)

        db.update_model_config(
            "u1", "m1", "gpt", "sk2", "https://api/v1", "private",
            thinking_enabled=False,
        )
        self.assertEqual(db.get_model_config("m1")["thinking_enabled"], 0)

        db.update_model_config(
            "u1", "m1", "gpt2", "sk3", "https://api/v1", "private",
            thinking_enabled=None,
        )
        kept = db.get_model_config("m1")
        self.assertEqual(kept["model_name"], "gpt2")
        self.assertEqual(kept["thinking_enabled"], 0)

    def test_thinking_enabled_migration_from_old_schema(self):
        """旧 schema 无 thinking_enabled 列时，迁移后旧行=1。"""
        import sqlite3

        from back_end.database.llm_config_database import LLMConfigDatabase

        # 先写一张不含 thinking_enabled 的旧表
        with sqlite3.connect(self._llm_test_db) as conn:
            conn.execute(
                """
                CREATE TABLE llm_model_configs (
                    name TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    model_name TEXT NOT NULL,
                    open_api_key TEXT NOT NULL,
                    base_url TEXT NOT NULL,
                    scope TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    context_window INTEGER NOT NULL DEFAULT 128000,
                    max_output_tokens INTEGER NOT NULL DEFAULT 8000,
                    use_proxy INTEGER NOT NULL DEFAULT 0,
                    UNIQUE(user_id, model_name, base_url)
                )
                """
            )
            conn.execute(
                """
                INSERT INTO llm_model_configs
                (name, user_id, model_name, open_api_key, base_url, scope)
                VALUES ('old', 'u1', 'm', 'k', 'https://x', 'private')
                """
            )
            conn.commit()

        LLMConfigDatabase._instance = None  # type: ignore[attr-defined]
        db = LLMConfigDatabase()
        row = db.get_model_config("old")
        self.assertIsNotNone(row)
        self.assertEqual(row["name"], "old")
        self.assertEqual(row["open_api_key"], "k")
        self.assertEqual(row["thinking_enabled"], 1)


if __name__ == "__main__":
    unittest.main()
