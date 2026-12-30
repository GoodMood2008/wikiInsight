"""FastAPI 骨架测试：健康检查与首页卡片。"""
from __future__ import annotations

import unittest

from fastapi.testclient import TestClient


class TestMainApp(unittest.TestCase):
    def setUp(self) -> None:
        from back_end.app.main import app

        self.client = TestClient(app)

    def test_health(self) -> None:
        resp = self.client.get("/wikiinsight/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_home_cards(self) -> None:
        resp = self.client.get("/wikiinsight/home/cards")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["items"][0]["kind"], "manual")

    def test_old_ops_prefix_gone(self) -> None:
        resp = self.client.get("/ops/health")
        self.assertEqual(resp.status_code, 404)
