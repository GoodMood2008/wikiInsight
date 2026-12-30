"""
test_secret_payload_guard.py — 字段名命中才拦截；正文出现 token 用词不误伤。
"""
from __future__ import annotations

import pytest

from back_end.wikiinsight.secret_payload_guard import SecretPayloadGuard


class TestSecretPayloadGuard:
    def test_theme_text_with_token_word_is_allowed(self) -> None:
        SecretPayloadGuard().assert_clean(
            {"themes": ["Token 刷新", "发布节奏"], "report_path": "reports/2026-12-30.md"}
        )

    def test_secret_key_is_rejected(self) -> None:
        with pytest.raises(RuntimeError, match="敏感字段"):
            SecretPayloadGuard().assert_clean({"token": "abc", "task_id": "t1"})
