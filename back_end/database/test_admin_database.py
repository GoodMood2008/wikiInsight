import os
import unittest


class TestAdminDatabase(unittest.TestCase):
    def setUp(self) -> None:
        # 使用单独的临时 db 文件，避免污染真实数据
        from back_end.database import admin_database as mod

        self.mod = mod
        self.db_path = os.path.join(
            os.path.dirname(mod._db_path()), "admin_test.db"  # type: ignore[attr-defined]
        )
        # 强制让 _db_path 指向测试文件
        def _test_db_path() -> str:
            return self.db_path

        mod._db_path = _test_db_path  # type: ignore[assignment]
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        mod.AdminDatabase._instance = None  # type: ignore[attr-defined]

    def tearDown(self) -> None:
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.mod.AdminDatabase._instance = None  # type: ignore[attr-defined]

    def test_add_and_list_admins(self) -> None:
        from back_end.database.admin_database import AdminDatabase

        db = AdminDatabase()
        self.assertEqual(db.list_admins(), [])
        db.add_admin("10041713")
        db.add_admin("u2")
        # 重复添加不应报错
        db.add_admin("10041713")
        admins = db.list_admins()
        self.assertIn("10041713", admins)
        self.assertIn("u2", admins)

    def test_is_admin_and_remove(self) -> None:
        from back_end.database.admin_database import AdminDatabase

        db = AdminDatabase()
        db.add_admin("u1")
        self.assertTrue(db.is_admin("u1"))
        self.assertFalse(db.is_admin("u2"))
        db.remove_admin("u1")
        self.assertFalse(db.is_admin("u1"))


if __name__ == "__main__":
    unittest.main()

